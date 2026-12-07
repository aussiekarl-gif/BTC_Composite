"""Deterministic tests for the bounded, paper-only Sydney capture gate."""
import datetime as dt
import unittest
from zoneinfo import ZoneInfo

from engines.research.cycle_mid_session_window_gate import bounded_window_gate

SYDNEY = ZoneInfo("Australia/Sydney")
UTC = dt.timezone.utc


class FakeClock:
    def __init__(self, current):
        self.current = current
        self.slept = []

    def now(self):
        return self.current

    def sleep(self, seconds):
        self.slept.append(seconds)
        self.current += dt.timedelta(seconds=seconds)


class CycleMidSessionWindowGateTests(unittest.TestCase):
    def test_summer_1055_is_eligible_after_five_minute_wait(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 10, 55, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["decision"], "ELIGIBLE_AFTER_BOUNDED_WAIT")
        self.assertEqual(clock.slept, [300.0])
        self.assertEqual(result["actual_sydney_local_time"][:16], "2026-12-08T11:00")

    def test_winter_1055_is_eligible_after_five_minute_wait(self):
        clock = FakeClock(dt.datetime(2027, 4, 7, 10, 55, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["actual_sydney_local_time"][:16], "2027-04-07T11:00")
        self.assertEqual(result["checked_at_utc"][:16], "2027-04-07T01:00")

    def test_in_window_start_does_not_sleep(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 11, 17, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["decision"], "ELIGIBLE_NOW")
        self.assertEqual(clock.slept, [])

    def test_more_than_five_minutes_before_window_skips_without_sleep(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 10, 54, 59, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertFalse(result["eligible"])
        self.assertEqual(result["decision"], "SKIP_WAIT_EXCEEDS_BOUND")
        self.assertEqual(clock.slept, [])

    def test_exactly_five_minutes_before_window_waits(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 10, 55, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertTrue(result["eligible"])
        self.assertEqual(result["waited_seconds"], 300)

    def test_at_or_after_1500_never_waits_or_captures(self):
        for hour, minute in ((15, 0), (15, 1)):
            with self.subTest(hour=hour, minute=minute):
                clock = FakeClock(dt.datetime(2026, 12, 8, hour, minute, tzinfo=SYDNEY))
                result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
                self.assertFalse(result["eligible"])
                self.assertEqual(result["decision"], "SKIP_OUTSIDE_FROZEN_WINDOW")
                self.assertEqual(clock.slept, [])

    def test_weekend_never_waits(self):
        clock = FakeClock(dt.datetime(2026, 12, 12, 10, 55, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertFalse(result["eligible"])
        self.assertEqual(clock.slept, [])

    def test_wait_that_does_not_reach_window_fails_closed(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 10, 55, tzinfo=SYDNEY))
        def short_sleep(seconds):
            clock.slept.append(seconds)
            clock.current += dt.timedelta(seconds=seconds - 1)
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=short_sleep)
        self.assertFalse(result["eligible"])
        self.assertEqual(result["decision"], "SKIP_WINDOW_NOT_OPEN_OR_ALREADY_CLOSED_AFTER_WAIT")

    def test_no_network_portfolio_orders_notifications_or_backfill(self):
        clock = FakeClock(dt.datetime(2026, 12, 8, 10, 55, tzinfo=SYDNEY))
        result = bounded_window_gate(now_fn=clock.now, sleep_fn=clock.sleep)
        self.assertEqual(result["source_requests_made"], 0)
        self.assertEqual(result["portfolio_reads_or_writes"], 0)
        self.assertEqual(result["broker_orders"], 0)
        self.assertEqual(result["ntfy_messages"], 0)
        self.assertFalse(result["backfill_allowed"])

    def test_invalid_wait_bound_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "non-negative integer"):
            bounded_window_gate(now_fn=lambda: dt.datetime.now(UTC), max_wait_seconds=-1)

    def test_naive_clock_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            bounded_window_gate(now_fn=lambda: dt.datetime(2026, 12, 8, 10, 55))


if __name__ == "__main__":
    unittest.main()
