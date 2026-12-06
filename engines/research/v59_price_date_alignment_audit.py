"""Read-only V5.9 price-date alignment audit against the verified Cycle close tape.

This is a diagnostic only. It never changes V5.9 inputs, immutable forward rows,
signals, sizing, portfolio data, broker state, Google Sheets, or notifications.
The comparison uses a tolerance because Blockchain market-price averages and
verified daily closes are not identical price definitions.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
from pathlib import Path
from typing import Any

GENESIS = "0" * 64
DEFAULT_TOLERANCE_PCT = 0.20
DEFAULT_LOOKBACK_ROWS = 10


def _date(value: str, label: str) -> dt.date:
    try:
        return dt.date.fromisoformat(str(value))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {label}: {value!r}") from exc


def _utc(value: str, label: str) -> dt.datetime:
    try:
        stamp = dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {label}: {value!r}") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError(f"{label} must be timezone-aware")
    return stamp.astimezone(dt.timezone.utc)


def _finite_positive(value: Any, label: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError(f"Invalid {label}") from exc
    if not math.isfinite(number) or number <= 0:
        raise ValueError(f"Invalid {label}")
    return number


def _read_v59(path: Path) -> list[dict]:
    if not path.is_file():
        raise FileNotFoundError(f"V5.9 tape not found: {path}")
    rows = []
    previous_day = None
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid V5.9 JSONL at line {line_number}") from exc
        if not isinstance(row, dict) or row.get("schema") != 1:
            raise ValueError(f"Unsupported V5.9 row at line {line_number}")
        if row.get("paper_only") is not True or row.get("asx_ibit_trade_executable") is not False:
            raise ValueError(f"V5.9 row is not explicitly paper-only at line {line_number}")
        signal_day = _date(row.get("signal_date"), "V5.9 signal date")
        captured = _utc(row.get("captured_at_utc"), "V5.9 capture timestamp")
        if (captured.date() - signal_day).days != 1:
            raise ValueError(f"V5.9 row is not captured on the next UTC calendar day at line {line_number}")
        if previous_day is not None and signal_day <= previous_day:
            raise ValueError("V5.9 dates must be strictly increasing and unique")
        row["_parsed_signal_day"] = signal_day
        row["_parsed_price"] = _finite_positive(row.get("btc_usd"), "V5.9 BTC/USD")
        rows.append(row)
        previous_day = signal_day
    return rows


def _cycle_signature(row: dict, columns: list[str]) -> str:
    canonical = {
        column: str(row[column])
        for column in columns
        if column != "row_hash"
    }
    payload = json.dumps(
        canonical, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _read_cycle(path: Path) -> dict[dt.date, float]:
    if not path.is_file():
        raise FileNotFoundError(f"Cycle close tape not found: {path}")
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        columns = list(reader.fieldnames or [])
        required = {
            "observation_date_utc", "btc_usd_observed_close",
            "prior_row_hash", "row_hash",
        }
        if not required.issubset(columns):
            raise ValueError("Cycle tape is missing required dated-price/hash columns")
        previous_hash = GENESIS
        previous_day = None
        result: dict[dt.date, float] = {}
        for line_number, row in enumerate(reader, 2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Malformed Cycle CSV row at line {line_number}")
            if row["prior_row_hash"] != previous_hash:
                raise ValueError(f"Cycle hash-chain link mismatch at line {line_number}")
            if row["row_hash"] != _cycle_signature(row, columns):
                raise ValueError(f"Cycle row hash mismatch at line {line_number}")
            observation_day = _date(
                row["observation_date_utc"], "Cycle observation date"
            )
            if previous_day is not None and observation_day <= previous_day:
                raise ValueError("Cycle observation dates must be strictly increasing")
            if observation_day in result:
                raise ValueError("Duplicate Cycle observation date")
            result[observation_day] = _finite_positive(
                row["btc_usd_observed_close"], "Cycle BTC/USD close"
            )
            previous_day = observation_day
            previous_hash = row["row_hash"]
    return result


def _error_pct(reference: float | None, observed: float) -> float | None:
    if reference is None:
        return None
    return abs(observed / reference - 1.0) * 100.0


def audit_price_date_alignment(
    v59_rows: list[dict],
    cycle_closes: dict[dt.date, float],
    *,
    tolerance_pct: float = DEFAULT_TOLERANCE_PCT,
    lookback_rows: int = DEFAULT_LOOKBACK_ROWS,
) -> dict:
    if not math.isfinite(tolerance_pct) or tolerance_pct <= 0:
        raise ValueError("Tolerance must be a finite positive percentage")
    if lookback_rows < 1:
        raise ValueError("Lookback must be at least one row")

    comparisons = []
    for row in v59_rows[-lookback_rows:]:
        day = row["_parsed_signal_day"]
        price = row["_parsed_price"]
        same_close = cycle_closes.get(day)
        prior_close = cycle_closes.get(day - dt.timedelta(days=1))
        same_error = _error_pct(same_close, price)
        prior_error = _error_pct(prior_close, price)

        if same_error is not None and prior_error is not None:
            if prior_error <= tolerance_pct and same_error > tolerance_pct:
                classification = "ONE_DAY_LAG"
            elif same_error <= tolerance_pct and prior_error > tolerance_pct:
                classification = "SAME_DATE"
            elif same_error <= tolerance_pct and prior_error <= tolerance_pct:
                classification = "AMBIGUOUS_ADJACENT_CLOSES"
            else:
                classification = "INCONCLUSIVE_PRICE_BASIS"
        elif same_error is not None:
            classification = (
                "SAME_DATE_ONLY" if same_error <= tolerance_pct
                else "INCONCLUSIVE_PRICE_BASIS"
            )
        elif prior_error is not None:
            classification = (
                "PRIOR_DAY_ONLY" if prior_error <= tolerance_pct
                else "INCONCLUSIVE_PRICE_BASIS"
            )
        else:
            classification = "NO_CYCLE_DATE_OVERLAP"

        comparisons.append({
            "signal_date": day.isoformat(),
            "v59_btc_usd": round(price, 8),
            "cycle_same_date_close_usd": (
                round(same_close, 8) if same_close is not None else None
            ),
            "same_date_abs_error_pct": (
                round(same_error, 6) if same_error is not None else None
            ),
            "cycle_prior_date_close_usd": (
                round(prior_close, 8) if prior_close is not None else None
            ),
            "prior_date_abs_error_pct": (
                round(prior_error, 6) if prior_error is not None else None
            ),
            "classification": classification,
        })

    counts: dict[str, int] = {}
    for item in comparisons:
        key = item["classification"]
        counts[key] = counts.get(key, 0) + 1
    lagged = counts.get("ONE_DAY_LAG", 0)
    same = counts.get("SAME_DATE", 0)
    decisive = lagged + same
    if decisive < 3:
        status = "INSUFFICIENT_OVERLAP"
    elif lagged >= 3 and lagged > 2 * same:
        status = "ONE_DAY_LAG_CONFIRMED_BY_CROSS_TAPE"
    elif same >= 3 and same > 2 * lagged:
        status = "SAME_DATE_ALIGNMENT"
    else:
        status = "MIXED_OR_INCONCLUSIVE"

    return {
        "kind": "V59_PRICE_DATE_ALIGNMENT_AUDIT_V1",
        "status": status,
        "label": "read_only_source_date_diagnostic_not_a_signal_or_model_change",
        "v59_rows_available": len(v59_rows),
        "cycle_close_dates_available": len(cycle_closes),
        "rows_compared": len(comparisons),
        "lookback_rows": lookback_rows,
        "tolerance_pct": tolerance_pct,
        "classification_counts": dict(sorted(counts.items())),
        "comparisons": comparisons,
        "interpretation": (
            "A prior-day match is a source-date warning, not a trading result. "
            "Blockchain market-price averages and verified daily closes are "
            "different price bases; the tolerance is deliberately explicit."
        ),
        "source_tapes_modified": False,
        "model_inputs_modified": False,
        "historical_rows_rewritten": False,
        "backfills_created": 0,
        "signals_or_orders_created": 0,
        "portfolio_or_sheet_writes": 0,
        "notifications_sent": 0,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Read-only V5.9 Blockchain chart-date versus verified Cycle close audit"
    )
    parser.add_argument("--v59", type=Path, required=True)
    parser.add_argument("--cycle", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--tolerance-pct", type=float, default=DEFAULT_TOLERANCE_PCT)
    parser.add_argument("--lookback-rows", type=int, default=DEFAULT_LOOKBACK_ROWS)
    args = parser.parse_args(argv)

    report = audit_price_date_alignment(
        _read_v59(args.v59),
        _read_cycle(args.cycle),
        tolerance_pct=args.tolerance_pct,
        lookback_rows=args.lookback_rows,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(report, sort_keys=True))
    if report["status"] == "ONE_DAY_LAG_CONFIRMED_BY_CROSS_TAPE":
        print("::warning::V5.9 Blockchain chart labels appear one UTC day later than verified Cycle closes; model and tape were not changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
