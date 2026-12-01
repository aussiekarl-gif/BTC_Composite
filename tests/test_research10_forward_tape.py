from datetime import datetime, timezone
import unittest

from engines.research.research10_forward_tape import (
    append_once, canonical_signal, make_observation,
)

COMPONENTS = ("puell_multiple", "mvrv", "mvrv_z_score", "transaction_fees", "terminal_price", "mctc")


def snap(day="2026-11-30", score=0.2):
    values = {k: score for k in COMPONENTS}
    return {
        "status": "complete",
        "generated_at_utc": "2026-12-01T03:00:00Z",
        "score_date": day,
        "composite_risk": score,
        "component_risk": values,
        "component_score_dates": {k: day for k in COMPONENTS},
        "latest_raw_source_date": day,
        "latest_cdd_date": day,
        "method": "test method",
        "weights": {k: 1.0 for k in COMPONENTS},
    }


def captured(s=None):
    return make_observation(s or snap(), datetime(2026, 12, 1, 4, tzinfo=timezone.utc), "testsha")


class ForwardTapeTests(unittest.TestCase):
    def test_complete_six_component_signal_is_canonicalized(self):
        self.assertAlmostEqual(canonical_signal(snap())["composite_risk"], 0.2)

    def test_incomplete_score_fails_closed(self):
        s = snap()
        s["status"] = "incomplete"
        with self.assertRaises(ValueError):
            canonical_signal(s)

    def test_wrong_component_date_fails_closed(self):
        s = snap()
        s["component_score_dates"]["mvrv"] = "2026-11-29"
        with self.assertRaises(ValueError):
            canonical_signal(s)

    def test_composite_must_equal_component_mean(self):
        s = snap()
        s["composite_risk"] = 0.22
        with self.assertRaises(ValueError):
            canonical_signal(s)

    def test_stale_snapshot_fails_closed(self):
        s = snap()
        s["generated_at_utc"] = "2026-11-29T00:00:00Z"
        with self.assertRaises(ValueError):
            make_observation(s, datetime(2026, 12, 1, 4, tzinfo=timezone.utc))

    def test_append_idempotent_for_same_signal_date(self):
        first = captured()
        ledger, added = append_once([], first)
        self.assertTrue(added)
        same_day, added_again = append_once(ledger, captured())
        self.assertFalse(added_again)
        self.assertEqual(same_day, ledger)

    def test_revision_for_recorded_day_is_rejected(self):
        first = captured()
        ledger, _ = append_once([], first)
        revised = snap(score=0.21)
        revised["component_risk"] = {k: 0.21 for k in COMPONENTS}
        changed = captured(revised)
        with self.assertRaisesRegex(ValueError, "revision"):
            append_once(ledger, changed)

    def test_ledger_rejects_backdated_append(self):
        later = captured(snap("2026-12-01"))
        earlier = captured(snap("2026-11-30"))
        ledger, _ = append_once([], later)
        with self.assertRaises(ValueError):
            append_once(ledger, earlier)
