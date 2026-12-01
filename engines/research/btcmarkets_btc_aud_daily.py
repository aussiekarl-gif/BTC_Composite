"""BTC Markets public BTC-AUD daily candle collector; research/provenance only."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

import requests

BASE_URL = "https://api.btcmarkets.net/v3/markets/BTC-AUD/candles"
METHOD_VERSION = "btcmarkets_btc_aud_daily_v1"
MAX_DAYS_PER_REQUEST = 999


def _utc_iso(day: date, end: bool = False) -> str:
    stamp = datetime.combine(day, datetime.min.time(), tzinfo=timezone.utc)
    if end:
        stamp += timedelta(days=1)
    return stamp.isoformat(timespec="microseconds").replace("+00:00", "Z")


def fetch_candles(start: date, end: date, get: Callable[..., Any] = requests.get) -> list[dict[str, Any]]:
    """Fetch daily BTC-AUD candles in bounded date windows; fail loudly on bad pages."""
    if end < start:
        raise ValueError("end date must be on or after start date")
    collected: dict[date, dict[str, Any]] = {}
    window_start = start
    while window_start <= end:
        window_end = min(end, window_start + timedelta(days=MAX_DAYS_PER_REQUEST - 1))
        params = {"timeWindow": "1d", "from": _utc_iso(window_start), "to": _utc_iso(window_end, end=True)}
        response = get(BASE_URL, params=params, timeout=30)
        response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, list):
            raise ValueError("BTC Markets candles response must be a JSON array")
        for candle in payload:
            if not isinstance(candle, (list, tuple)) or len(candle) < 5:
                raise ValueError(f"Unexpected candle format: {candle!r}")
            timestamp = datetime.fromisoformat(str(candle[0]).replace("Z", "+00:00"))
            day = timestamp.astimezone(timezone.utc).date()
            if day < window_start or day > window_end:
                continue
            close = float(candle[4])
            if close <= 0:
                raise ValueError(f"Non-positive BTC-AUD close for {day}")
            if day in collected:
                raise ValueError(f"Duplicate daily candle: {day}")
            collected[day] = {"date": day.isoformat(), "close": close,
                              "open": float(candle[1]), "high": float(candle[2]),
                              "low": float(candle[3]), "volume_btc": float(candle[5]) if len(candle) > 5 else None}
        window_start = window_end + timedelta(days=1)
    if not collected:
        raise ValueError("BTC Markets returned no candles for requested date range")
    ordered = [collected[d] for d in sorted(collected)]
    # Exact requested calendar coverage is required; no interpolation or silently missing edges.
    expected_dates = [start + timedelta(days=i) for i in range((end - start).days + 1)]
    observed_dates = [date.fromisoformat(row["date"]) for row in ordered]
    if observed_dates != expected_dates:
        missing = sorted(set(expected_dates) - set(observed_dates))
        unexpected = sorted(set(observed_dates) - set(expected_dates))
        raise ValueError(f"Daily candle coverage mismatch; missing={missing[:5]}, unexpected={unexpected[:5]}")
    return ordered


def write_output(rows: list[dict[str, Any]], output: Path, start: date, end: date) -> dict[str, Any]:
    output.parent.mkdir(parents=True, exist_ok=True)
    fields = ["date", "close", "open", "high", "low", "volume_btc"]
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    meta = {
        "source": "BTC Markets public BTC-AUD market candles",
        "source_url": BASE_URL,
        "market": "BTC-AUD",
        "interval": "1d",
        "quote_currency": "AUD",
        "close_definition": "BTC Markets daily candle close, UTC date",
        "requested_start": start.isoformat(),
        "requested_end": end.isoformat(),
        "first_observation": rows[0]["date"],
        "last_observation": rows[-1]["date"],
        "row_count": len(rows),
        "csv_sha256": digest,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "method_version": METHOD_VERSION,
        "limitations": ["Exchange-specific price, not a multi-exchange index",
                       "Historical provider vintage is not guaranteed immutable; preserve captured files and hashes"],
    }
    output.with_suffix(".metadata.json").write_text(json.dumps(meta, indent=2) + "\\n", encoding="utf-8")
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", type=date.fromisoformat, default=date(2017, 1, 1))
    # Daily close is only final after the UTC day is complete; exclude today's partial candle.
    parser.add_argument("--end", type=date.fromisoformat, default=datetime.now(timezone.utc).date() - timedelta(days=1))
    parser.add_argument("--output", type=Path, default=Path("artifacts/btcmarkets_btc_aud_daily.csv"))
    args = parser.parse_args()
    rows = fetch_candles(args.start, args.end)
    meta = write_output(rows, args.output, args.start, args.end)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
