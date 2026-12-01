"""Immutable daily prospective Research10 score tape (research only).

Captures the first complete, fresh daily score for each score date. Revisions to
already-recorded dates are rejected rather than silently replacing evidence.
No orders, portfolio changes, notifications, or Production policy changes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import date, datetime, timezone, timedelta
from pathlib import Path
from typing import Any

COMPONENTS = (
    "puell_multiple", "mvrv", "mvrv_z_score", "transaction_fees",
    "terminal_price", "mctc",
)
SCHEMA_VERSION = 1
MAX_SNAPSHOT_AGE_HOURS = 36
MAX_SCORE_LAG_DAYS = 2


def parse_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("timestamp must include timezone")
    return dt.astimezone(timezone.utc)


def canonical_signal(snapshot: dict[str, Any]) -> dict[str, Any]:
    """Stable signal payload; excludes generated timestamp and Git commit."""
    if snapshot.get("status") != "complete":
        raise ValueError("Research10 snapshot is incomplete")
    score_day = date.fromisoformat(snapshot["score_date"])
    score = snapshot.get("composite_risk")
    component = snapshot.get("component_risk")
    dates = snapshot.get("component_score_dates")
    if not isinstance(component, dict) or not isinstance(dates, dict):
        raise ValueError("Missing component risk/date dictionaries")
    if set(component) != set(COMPONENTS) or set(dates) != set(COMPONENTS):
        raise ValueError("Research10 must contain exactly the six defined components")
    numbers = [float(component[k]) for k in COMPONENTS]
    if any(not 0.0 <= x <= 1.0 for x in numbers):
        raise ValueError("Component risk values must be in [0,1]")
    if any(dates[k] != score_day.isoformat() for k in COMPONENTS):
        raise ValueError("Component risk dates must match the composite score date")
    score = float(score)
    if not 0.0 <= score <= 1.0 or abs(score - sum(numbers) / 6) > 1e-9:
        raise ValueError("Composite score does not equal the six-component mean")
    return {
        "score_date": score_day.isoformat(),
        "composite_risk": score,
        "component_risk": {k: float(component[k]) for k in COMPONENTS},
        "component_score_dates": {k: dates[k] for k in COMPONENTS},
        "latest_raw_source_date": snapshot.get("latest_raw_source_date"),
        "latest_cdd_date": snapshot.get("latest_cdd_date"),
        "method": snapshot.get("method"),
        "weights": snapshot.get("weights"),
    }


def make_observation(snapshot: dict[str, Any], captured_at_utc: datetime,
                    code_sha: str = "") -> dict[str, Any]:
    if captured_at_utc.tzinfo is None:
        raise ValueError("Capture timestamp must be timezone aware")
    captured = captured_at_utc.astimezone(timezone.utc)
    generated = parse_utc(snapshot["generated_at_utc"])
    age_hours = (captured - generated).total_seconds() / 3600
    if age_hours < -0.05 or age_hours > MAX_SNAPSHOT_AGE_HOURS:
        raise ValueError("Snapshot is future-dated or stale")
    signal = canonical_signal(snapshot)
    score_date = date.fromisoformat(signal["score_date"])
    lag = (captured.date() - score_date).days
    if lag < 0 or lag > MAX_SCORE_LAG_DAYS:
        raise ValueError("Snapshot score date is future-dated or stale")
    signal_json = json.dumps(signal, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return {
        "schema_version": SCHEMA_VERSION,
        "captured_at_utc": captured.isoformat().replace("+00:00", "Z"),
        "snapshot_generated_at_utc": generated.isoformat().replace("+00:00", "Z"),
        "score_date": signal["score_date"],
        "code_sha": code_sha or None,
        "signal": signal,
        "signal_sha256": hashlib.sha256(signal_json.encode()).hexdigest(),
        "research_only": True,
        "execution_or_order": False,
        "forward_outcomes_added": False,
    }


def append_once(old_records: list[dict[str, Any]], new_record: dict[str, Any]) -> tuple[list[dict[str, Any]], bool]:
    day = new_record["score_date"]
    existing = [r for r in old_records if r.get("score_date") == day]
    if existing:
        if len(existing) != 1:
            raise ValueError("Ledger contains duplicate score-date records")
        if existing[0].get("signal_sha256") != new_record.get("signal_sha256"):
            raise ValueError(f"Score-date revision detected for {day}; immutable tape not changed")
        return old_records, False
    if old_records and day <= old_records[-1].get("score_date", ""):
        raise ValueError("New score date must be later than the last ledger date")
    return old_records + [new_record], True


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    records = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        item = json.loads(line)
        if not isinstance(item, dict):
            raise ValueError(f"Invalid record on line {line_no}")
        records.append(item)
    days = [r.get("score_date") for r in records]
    if days != sorted(days) or len(days) != len(set(days)):
        raise ValueError("Existing ledger is not strictly sorted/unique by score_date")
    return records


def write_jsonl(path: Path, records: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, sort_keys=True, allow_nan=False) + "\n"
                            for r in records), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", type=Path, default=Path("data/research10_daily_snapshot.json"))
    parser.add_argument("--old", type=Path, default=Path("data/research10_forward/daily_observations.jsonl"))
    parser.add_argument("--new", type=Path, default=Path("data/research10_forward/daily_observations.jsonl"))
    parser.add_argument("--scorecard", type=Path, default=Path("data/research10_forward/scorecard.json"))
    parser.add_argument("--code-sha", default="")
    args = parser.parse_args()
    snapshot = json.loads(args.snapshot.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    record = make_observation(snapshot, now, args.code_sha)
    old = read_jsonl(args.old)
    new, appended = append_once(old, record)
    write_jsonl(args.new, new)
    summary = {
        "status": "RESEARCH_ONLY_FORWARD_OBSERVATION",
        "observations": len(new),
        "last_score_date": new[-1]["score_date"] if new else None,
        "new_day_appended": appended,
        "current_capture_score_date": record["score_date"],
        "score_revision_protection": "ENABLED",
        "future_market_outcomes_recorded": False,
        "no_orders_or_production_changes": True,
    }
    args.scorecard.parent.mkdir(parents=True, exist_ok=True)
    args.scorecard.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
