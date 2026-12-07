"""Bounded DST-aware pre-window gate for one paper-only Cycle capture attempt.

This helper performs no provider requests and changes no source tape.  It is
used only by the 00:55 UTC scheduled attempt, which is 10:55 Sydney in AEST
and 11:55 Sydney in AEDT.  In AEST it may wait at most five minutes for 11:00.
The downstream collector re-checks actual receipt time and remains authoritative.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import time
from zoneinfo import ZoneInfo

from engines.research.cycle_microstructure_mid_session_backup import (
    EARLIEST,
    FIRST_DATE,
    LATEST_EXCLUSIVE,
    SYDNEY,
    eligibility,
)


def bounded_window_gate(
    *,
    now_fn=None,
    sleep_fn=None,
    max_wait_seconds: int = 300,
) -> dict:
    """Return strict eligibility, waiting no longer than the supplied bound."""
    if isinstance(max_wait_seconds, bool) or not isinstance(max_wait_seconds, int) or max_wait_seconds < 0:
        raise ValueError("max_wait_seconds must be a non-negative integer")
    now_fn = now_fn or (lambda: dt.datetime.now(dt.timezone.utc))
    sleep_fn = sleep_fn or time.sleep

    initial = now_fn()
    initial_status = eligibility(initial)
    local = initial.astimezone(SYDNEY)
    result = {
        **initial_status,
        "initial_checked_at_utc": initial.astimezone(dt.timezone.utc).isoformat(),
        "wait_performed": False,
        "waited_seconds": 0,
        "max_wait_seconds": max_wait_seconds,
        "source_requests_made": 0,
        "portfolio_reads_or_writes": 0,
        "broker_orders": 0,
        "ntfy_messages": 0,
        "backfill_allowed": False,
    }
    if initial_status["eligible"]:
        result["decision"] = "ELIGIBLE_NOW"
        return result

    # Only a weekday shortly before 11:00 may wait.  Old dates, weekends,
    # and late starts remain immediate skips.
    if local.date() < FIRST_DATE or local.weekday() >= 5 or local.time() >= LATEST_EXCLUSIVE:
        result["decision"] = "SKIP_OUTSIDE_FROZEN_WINDOW"
        return result

    target = local.replace(
        hour=EARLIEST.hour,
        minute=EARLIEST.minute,
        second=0,
        microsecond=0,
    )
    wait_seconds = max(0.0, (target - local).total_seconds())
    result["wait_target_sydney"] = target.isoformat()
    result["required_wait_seconds"] = int(wait_seconds)
    if wait_seconds <= 0 or wait_seconds > max_wait_seconds:
        result["decision"] = "SKIP_WAIT_EXCEEDS_BOUND"
        return result

    sleep_fn(wait_seconds)
    after = now_fn()
    after_status = eligibility(after)
    result.update(after_status)
    result["wait_performed"] = True
    result["waited_seconds"] = int(wait_seconds)
    result["checked_after_wait_utc"] = after.astimezone(dt.timezone.utc).isoformat()
    result["decision"] = (
        "ELIGIBLE_AFTER_BOUNDED_WAIT"
        if after_status["eligible"]
        else "SKIP_WINDOW_NOT_OPEN_OR_ALREADY_CLOSED_AFTER_WAIT"
    )
    return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Bounded no-network Sydney research capture window gate")
    parser.add_argument("--max-wait-seconds", type=int, default=300)
    args = parser.parse_args(argv)
    result = bounded_window_gate(max_wait_seconds=args.max_wait_seconds)
    print(json.dumps(result, sort_keys=True))
    return 0 if result["eligible"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
