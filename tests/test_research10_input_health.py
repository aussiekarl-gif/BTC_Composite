"""Focused tests for Research10 observation-level freshness diagnostics."""
from __future__ import annotations
import ast
import datetime
from pathlib import Path
import unittest
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "engines" / "research" / "cowen_onchain_risk_app.py"

def load_health_function():
    tree = ast.parse(APP.read_text(encoding="utf-8"))
    node = next(item for item in tree.body if isinstance(item, ast.FunctionDef)
                and item.name == "research10_input_health")
    namespace = {"pd": pd, "datetime": datetime.datetime, "timezone": datetime.timezone}
    exec(compile(ast.Module(body=[node], type_ignores=[]), str(APP), "exec"), namespace)
    return namespace[node.name]

research10_input_health = load_health_function()

class Research10InputHealthTests(unittest.TestCase):
    def test_latest_non_missing_observation_drives_age_and_status(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        dates = pd.date_range(end=today, periods=5, freq="D", tz="UTC")
        frame = pd.DataFrame({
            "puell_multiple_explore21": [1., 2., 3., 4., float("nan")],
            "mvrv_explore21": [1., 2., float("nan"), float("nan"), float("nan")],
            "mvrv_z_score_explore21": [float("nan")] * 5,
        }, index=dates)
        rows = {r["Input / dependency"]: r for r in research10_input_health(frame)}
        self.assertEqual(rows["Puell Multiple"]["Latest date"], (today-datetime.timedelta(days=1)).isoformat())
        self.assertEqual(rows["Puell Multiple"]["Age (days)"], 1)
        self.assertEqual(rows["Puell Multiple"]["Status"], "CURRENT")
        self.assertEqual(rows["MVRV"]["Age (days)"], 3)
        self.assertEqual(rows["MVRV"]["Status"], "LAGGING")
        self.assertEqual(rows["MVRV Z-Score"]["Status"], "MISSING")

    def test_stale_observation_is_not_labelled_current(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        old = pd.Timestamp(today-datetime.timedelta(days=8), tz="UTC")
        frame = pd.DataFrame({"puell_multiple_explore21": [1.]}, index=[old])
        row = next(r for r in research10_input_health(frame) if r["Input / dependency"] == "Puell Multiple")
        self.assertEqual(row["Age (days)"], 8)
        self.assertEqual(row["Status"], "STALE")

    def test_fee_source_label_uses_latest_valid_observation(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        dates = pd.date_range(end=today, periods=3, freq="D", tz="UTC")
        frame = pd.DataFrame({
            "transaction_fees_btc_candidate": [1.1, 1.2, float("nan")],
            "transaction_fees_btc_source": ["Coin Metrics", "Aethereal", None],
        }, index=dates)
        row = next(r for r in research10_input_health(frame) if r["Input / dependency"] == "Transaction fees (BTC)")
        self.assertEqual(row["Source / note"], "Aethereal (latest available observation)")
        self.assertEqual(row["Latest date"], (today-datetime.timedelta(days=1)).isoformat())

    def test_missing_frame_reports_missing(self):
        rows = research10_input_health(pd.DataFrame())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["Status"], "MISSING")

    def test_timezone_naive_index_is_treated_as_utc(self):
        today = datetime.datetime.now(datetime.timezone.utc).date()
        yesterday = pd.Timestamp(today-datetime.timedelta(days=1))
        frame = pd.DataFrame({"mvrv_explore21": [1.]}, index=[yesterday])
        row = next(r for r in research10_input_health(frame) if r["Input / dependency"] == "MVRV")
        self.assertEqual(row["Latest date"], yesterday.date().isoformat())
        self.assertEqual(row["Status"], "CURRENT")

if __name__ == "__main__":
    unittest.main()
