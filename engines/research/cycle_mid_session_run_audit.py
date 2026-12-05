"""Research-only audit of actual GitHub Actions starts vs Cycle mid-session rows.

This is a read-only diagnostic. A scheduled run is never treated as a market
capture: only a validated row in the immutable source tape counts as captured.
The report helps distinguish no observed run, starts outside the Sydney window,
in-window runs without a published row, and possible overnight queue spillover.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
from collections import Counter, defaultdict
from pathlib import Path

from engines.research.cycle_mid_session_capture_health import (
    SYDNEY,
    latest_completed_sydney_weekday,
)
from engines.research.cycle_mid_session_signal_tape import (
    FIRST_ELIGIBLE_DATE,
    read_tape,
)

UTC = dt.timezone.utc
WINDOW_START = dt.time(11, 0)
WINDOW_END = dt.time(15, 0)
OVERNIGHT_SPILLOVER_END = dt.time(3, 0)
WORKFLOW_ID = 389858849


def _aware(value: str | dt.datetime, label: str) -> dt.datetime:
    try:
        stamp = value if isinstance(value, dt.datetime) else dt.datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid {label}") from exc
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError(f"{label} must be timezone-aware")
    return stamp.astimezone(UTC)


def flatten_workflow_runs(payload) -> list[dict]:
    """Accept one API page, gh --paginate --slurp pages, or a flat run list."""
    found: list[dict] = []

    def visit(value):
        if isinstance(value, dict):
            if isinstance(value.get("workflow_runs"), list):
                for run in value["workflow_runs"]:
                    if isinstance(run, dict):
                        found.append(run)
                return
            if "id" in value and "event" in value:
                found.append(value)
        elif isinstance(value, list):
            for item in value:
                visit(item)

    visit(payload)
    return found


def _normalise_runs(payload, *, latest_date: dt.date) -> tuple[dict[dt.date, list[dict]], int]:
    grouped: dict[dt.date, list[dict]] = defaultdict(list)
    examined = 0
    seen_ids: set[str] = set()
    for raw in flatten_workflow_runs(payload):
        if str(raw.get("workflow_id", "")) != str(WORKFLOW_ID):
            continue
        if raw.get("event") != "schedule" or raw.get("head_branch") != "main":
            continue
        run_id = str(raw.get("id", ""))
        if not run_id:
            raise ValueError("Scheduled workflow run is missing its run id")
        if run_id in seen_ids:
            raise ValueError(f"Duplicate scheduled workflow run id: {run_id}")
        seen_ids.add(run_id)
        started_raw = raw.get("run_started_at")
        created_raw = raw.get("created_at")
        if started_raw:
            stamp = _aware(started_raw, f"run {run_id} start")
            started = True
        elif created_raw:
            stamp = _aware(created_raw, f"run {run_id} creation")
            started = False
        else:
            raise ValueError(f"Scheduled workflow run {run_id} has no start or creation time")
        local = stamp.astimezone(SYDNEY)
        day = local.date()
        # Keep one additional local date so a delayed Friday run beginning just
        # after midnight Saturday can be shown as a possible spillover, never as
        # a Friday capture.
        if FIRST_ELIGIBLE_DATE <= day <= latest_date + dt.timedelta(days=1):
            local_time = local.timetz().replace(tzinfo=None)
            in_window = started and WINDOW_START <= local_time < WINDOW_END
            grouped[day].append({
                "run_id": run_id,
                "started_at_utc": stamp.isoformat() if started else None,
                "created_at_utc": _aware(created_raw, f"run {run_id} creation").isoformat() if created_raw else None,
                "sydney_date": day.isoformat(),
                "sydney_local_time": local.isoformat(),
                "actual_start_in_capture_window": in_window,
                "started": started,
                "status": str(raw.get("status") or "unknown"),
                "conclusion": raw.get("conclusion"),
                "url": raw.get("html_url"),
            })
            examined += 1
    for day_runs in grouped.values():
        day_runs.sort(key=lambda r: (r["started_at_utc"] or r["created_at_utc"] or "", r["run_id"]))
    return grouped, examined


def audit_schedule_coverage(*, now_utc: dt.datetime, rows: list[dict], workflow_run_payload) -> dict:
    now = _aware(now_utc, "audit time")
    latest = latest_completed_sydney_weekday(now.astimezone(SYDNEY))
    expected: list[dt.date] = []
    cursor = FIRST_ELIGIBLE_DATE
    while latest is not None and cursor <= latest:
        if cursor.weekday() < 5:
            expected.append(cursor)
        cursor += dt.timedelta(days=1)

    row_by_date: dict[dt.date, dict] = {}
    for row in rows:
        day = dt.date.fromisoformat(str(row["research_sydney_date"]))
        if day in row_by_date:
            raise ValueError(f"Duplicate immutable source row for {day.isoformat()}")
        stamp = _aware(row["captured_at_utc"], "source receipt")
        if stamp.astimezone(SYDNEY).date() != day:
            raise ValueError(f"Source row for {day.isoformat()} has a receipt on another Sydney date")
        row_by_date[day] = row

    runs_by_date, examined = _normalise_runs(workflow_run_payload, latest_date=latest or FIRST_ELIGIBLE_DATE)
    missing = []
    captured = []
    reason_counts = Counter()

    for day in expected:
        row = row_by_date.get(day)
        same_day_runs = runs_by_date.get(day, [])
        if row:
            captured.append(day.isoformat())
            continue

        in_window = [r for r in same_day_runs if r["actual_start_in_capture_window"]]
        started_outside = [r for r in same_day_runs if r["started"] and not r["actual_start_in_capture_window"]]
        queued = [r for r in same_day_runs if not r["started"]]
        next_day = runs_by_date.get(day + dt.timedelta(days=1), [])
        spillover = [
            r for r in next_day
            if r["started"]
            and _aware(r["started_at_utc"], "spillover run start").date() == day
            and dt.time(0, 0) <= dt.time.fromisoformat(r["sydney_local_time"].split("T")[1][:8]) < OVERNIGHT_SPILLOVER_END
        ]

        if in_window:
            reason = "IN_WINDOW_SCHEDULE_RUN_WITHOUT_PUBLISHED_SOURCE_ROW"
        elif started_outside and spillover:
            reason = "OUTSIDE_WINDOW_RUNS_AND_POSSIBLE_OVERNIGHT_SPILLOVER"
        elif started_outside:
            reason = "SCHEDULE_RUNS_STARTED_OUTSIDE_SYDNEY_WINDOW"
        elif queued:
            reason = "SCHEDULE_RUN_CREATED_BUT_NOT_STARTED"
        elif spillover:
            reason = "POSSIBLE_OVERNIGHT_DELAYED_SCHEDULE_RUN"
        else:
            reason = "NO_SCHEDULE_RUN_START_OBSERVED"

        reason_counts[reason] += 1
        missing.append({
            "sydney_date": day.isoformat(),
            "reason_code": reason,
            "same_date_scheduled_runs": same_day_runs,
            "possible_next_date_overnight_spillover_runs": spillover,
            "interpretation": (
                "Actual run-start evidence only; it does not establish a successful provider capture."
                if same_day_runs or spillover else
                "No matching schedule run was present in the queried Actions history."
            ),
        })

    sydney_now = now.astimezone(SYDNEY)
    return {
        "kind": "RESEARCH_CYCLE_MID_SESSION_ACTIONS_RUN_AUDIT_V1",
        "workflow_id": WORKFLOW_ID,
        "audited_at_utc": now.isoformat(),
        "audited_sydney_local": sydney_now.isoformat(),
        "first_eligible_sydney_date": FIRST_ELIGIBLE_DATE.isoformat(),
        "latest_completed_sydney_weekday": latest.isoformat() if latest else None,
        "capture_window_sydney": {
            "start_inclusive": WINDOW_START.isoformat(),
            "end_exclusive": WINDOW_END.isoformat(),
        },
        "expected_completed_weekdays": len(expected),
        "verified_source_rows_for_completed_weekdays": len(captured),
        "captured_sydney_dates": captured,
        "missing_completed_weekday_count": len(missing),
        "missing_reason_counts": dict(sorted(reason_counts.items())),
        "missing_completed_weekdays": missing,
        "schedule_runs_examined": examined,
        "source_tape_integrity": "CLI_READ_TAPE_HASH_CHAIN_VALIDATED; pure audit accepts caller-supplied rows",
        "method": {
            "capture_is_counted_only_when_immutable_source_row_exists": True,
            "schedule_launch_or_run_start_is_not_a_capture": True,
            "run_start_window_uses_actual_Australia_Sydney_time": True,
            "possible_overnight_spillover_is_labelled_uncertain": True,
            "workflow_dispatch_and_non_main_runs_excluded_from_schedule_cause_counts": True,
            "other_workflow_runs_excluded_by_numeric_workflow_id": True,
            "missing_dates_backfilled": False,
            "source_tape_modified": False,
            "trading_signals_modified": False,
            "portfolio_writes": 0,
            "broker_orders": 0,
            "ntfy_messages": 0,
        },
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=Path, required=True, help="GitHub Actions workflow-runs API JSON")
    parser.add_argument("--output", type=Path, default=Path("artifacts/mid_session_capture/run_coverage_audit.json"))
    args = parser.parse_args(argv)
    payload = json.loads(args.runs.read_text(encoding="utf-8"))
    result = audit_schedule_coverage(
        now_utc=dt.datetime.now(UTC),
        rows=read_tape(),
        workflow_run_payload=payload,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("CYCLE_MID_SESSION_RUN_AUDIT " + json.dumps(result, sort_keys=True))
    if result["missing_completed_weekday_count"]:
        print("::warning::Research mid-session capture gaps remain; see the run audit artifact. No backfill.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
