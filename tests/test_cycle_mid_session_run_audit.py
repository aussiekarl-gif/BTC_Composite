import datetime as dt
import unittest

from engines.research.cycle_mid_session_run_audit import (
    audit_schedule_coverage,
    flatten_workflow_runs,
)

UTC = dt.timezone.utc


def row(day, captured_utc, row_hash=None):
    return {
        "research_sydney_date": day,
        "captured_at_utc": captured_utc,
        "row_hash": row_hash or ("a" * 64),
    }


def run(run_id, started_utc, *, event="schedule", branch="main", conclusion="success", status="completed", created_utc=None):
    return {
        "id": run_id,
        "workflow_id": 389858849,
        "event": event,
        "head_branch": branch,
        "run_started_at": started_utc,
        "created_at": created_utc or started_utc,
        "status": status,
        "conclusion": conclusion,
        "html_url": f"https://github.com/example/repo/actions/runs/{run_id}",
    }


class CycleMidSessionRunAuditTests(unittest.TestCase):
    def setUp(self):
        # Sunday morning AEDT: the last completed eligible weekday is Friday 4 Dec.
        self.now = dt.datetime(2026, 12, 5, 22, 0, tzinfo=UTC)

    def test_slurped_paginated_api_payload_is_flattened(self):
        payload = [
            {"total_count": 2, "workflow_runs": [run(1, "2026-12-04T01:11:00Z")]},
            {"total_count": 2, "workflow_runs": [run(2, "2026-12-04T11:30:00Z")]},
        ]
        self.assertEqual([r["id"] for r in flatten_workflow_runs(payload)], [1, 2])

    def test_actual_in_window_start_without_row_is_not_called_a_capture(self):
        payload = {"workflow_runs": [run(1, "2026-12-04T01:11:00Z")]}
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "IN_WINDOW_SCHEDULE_RUN_WITHOUT_PUBLISHED_SOURCE_ROW")
        self.assertEqual(report["verified_source_rows_for_completed_weekdays"], 0)
        self.assertTrue(report["method"]["schedule_launch_or_run_start_is_not_a_capture"])

    def test_outside_window_runs_are_distinguished_from_no_run(self):
        payload = {"workflow_runs": [
            run(1, "2026-12-04T11:30:00Z"),
            run(2, "2026-12-04T13:33:00Z"),
        ]}
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "OUTSIDE_WINDOW_RUNS_AND_POSSIBLE_OVERNIGHT_SPILLOVER")
        self.assertEqual(len(friday["same_date_scheduled_runs"]), 1)
        self.assertEqual(len(friday["possible_next_date_overnight_spillover_runs"]), 1)

    def test_no_run_record_is_not_mislabelled_as_provider_failure(self):
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload={"workflow_runs": []})
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "NO_SCHEDULE_RUN_START_OBSERVED")
        self.assertIn("No matching schedule run", friday["interpretation"])

    def test_source_row_is_the_only_capture_evidence(self):
        payload = {"workflow_runs": [run(1, "2026-12-04T11:30:00Z")]}
        rows = [row("2026-12-04", "2026-12-04T01:11:50Z")]
        report = audit_schedule_coverage(now_utc=self.now, rows=rows, workflow_run_payload=payload)
        self.assertIn("2026-12-04", report["captured_sydney_dates"])
        self.assertNotIn("2026-12-04", [x["sydney_date"] for x in report["missing_completed_weekdays"]])

    def test_manual_and_non_main_runs_are_excluded_from_schedule_reason(self):
        payload = {"workflow_runs": [
            run(1, "2026-12-04T01:11:00Z", event="workflow_dispatch"),
            run(2, "2026-12-04T01:12:00Z", branch="research/test"),
        ]}
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "NO_SCHEDULE_RUN_START_OBSERVED")
        self.assertEqual(report["schedule_runs_examined"], 0)

    def test_other_workflow_runs_are_excluded(self):
        other = run(99, "2026-12-04T01:11:00Z")
        other["workflow_id"] = 12345
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload={"workflow_runs": [other]})
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "NO_SCHEDULE_RUN_START_OBSERVED")
        self.assertEqual(report["schedule_runs_examined"], 0)

    def test_queued_run_without_start_is_not_counted_as_capture(self):
        queued = run(1, None, status="queued", conclusion=None, created_utc="2026-12-04T01:11:00Z")
        queued["run_started_at"] = None
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload={"workflow_runs": [queued]})
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "SCHEDULE_RUN_CREATED_BUT_NOT_STARTED")

    def test_failed_in_window_run_is_preserved_as_failure_evidence(self):
        payload = {"workflow_runs": [run(1, "2026-12-04T01:11:00Z", conclusion="failure")]}
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertEqual(friday["reason_code"], "IN_WINDOW_SCHEDULE_RUN_WITHOUT_PUBLISHED_SOURCE_ROW")
        self.assertEqual(friday["same_date_scheduled_runs"][0]["conclusion"], "failure")

    def test_dst_actual_sydney_window_is_used(self):
        # 01:11 UTC on 4 Dec is 12:11 AEDT, inside the actual 11:00-15:00 window.
        payload = {"workflow_runs": [run(1, "2026-12-04T01:11:00Z")]}
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)
        friday = next(x for x in report["missing_completed_weekdays"] if x["sydney_date"] == "2026-12-04")
        self.assertTrue(friday["same_date_scheduled_runs"][0]["actual_start_in_capture_window"])

    def test_duplicate_source_dates_are_rejected(self):
        rows = [row("2026-12-04", "2026-12-04T01:11:50Z"), row("2026-12-04", "2026-12-04T01:12:00Z")]
        with self.assertRaisesRegex(ValueError, "Duplicate immutable source row"):
            audit_schedule_coverage(now_utc=self.now, rows=rows, workflow_run_payload=[])

    def test_naive_source_or_run_timestamps_are_rejected(self):
        rows = [row("2026-12-04", "2026-12-04T01:11:50")]
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            audit_schedule_coverage(now_utc=self.now, rows=rows, workflow_run_payload=[])
        payload = {"workflow_runs": [run(1, "2026-12-04T01:11:00")]}
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=payload)

    def test_weekend_is_not_added_as_an_expected_session(self):
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=[])
        self.assertEqual(report["latest_completed_sydney_weekday"], "2026-12-04")
        self.assertNotIn("2026-12-05", [x["sydney_date"] for x in report["missing_completed_weekdays"]])

    def test_no_side_effects_and_no_backfill_are_explicit(self):
        report = audit_schedule_coverage(now_utc=self.now, rows=[], workflow_run_payload=[])
        method = report["method"]
        self.assertFalse(method["missing_dates_backfilled"])
        self.assertFalse(method["source_tape_modified"])
        self.assertFalse(method["trading_signals_modified"])
        self.assertEqual(method["portfolio_writes"], 0)
        self.assertEqual(method["broker_orders"], 0)
        self.assertEqual(method["ntfy_messages"], 0)


if __name__ == "__main__":
    unittest.main()
