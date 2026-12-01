import unittest
from datetime import date, timedelta
from engines.research.research10_forward_grader import grade_one, summarize, load_prices

def record(day="2026-01-01", risk=0.25):
    return {"score_date": day, "signal_sha256": "abc", "signal": {"composite_risk": risk}}
def prices_from(start, values):
    d = date.fromisoformat(start)
    return {d + timedelta(days=i): float(v) for i, v in enumerate(values)}

class Research10ForwardGraderTests(unittest.TestCase):
    def test_complete_horizon_metrics(self):
        out = grade_one(record(), prices_from("2026-01-01", [100, 120, 90]), horizons=(2,))["horizons"]["2d"]
        self.assertEqual(out["status"], "COMPLETE")
        self.assertAlmostEqual(out["forward_return"], -0.10)
        self.assertAlmostEqual(out["max_drawdown"], -0.25)
        self.assertAlmostEqual(out["max_runup"], 0.20)
    def test_future_horizon_not_fabricated(self):
        out = grade_one(record(), prices_from("2026-01-01", [100, 102, 101]), horizons=(5,))["horizons"]["5d"]
        self.assertEqual(out["status"], "NOT_YET_COMPLETE")
        self.assertNotIn("forward_return", out)
    def test_missing_price_coverage_detected(self):
        start = date(2026, 1, 1)
        prices = {start: 100, start + timedelta(days=1): 110, start + timedelta(days=3): 105}
        out = grade_one(record(), prices, horizons=(3,))["horizons"]["3d"]
        self.assertEqual(out["status"], "INCOMPLETE_PRICE_COVERAGE")
    def test_invalid_risk_rejected(self):
        with self.assertRaises(ValueError): grade_one(record(risk=1.01), {date(2026,1,1):100}, horizons=())
    def test_summary_fixed_buckets(self):
        summary = summarize([])
        self.assertEqual(len(summary["horizons"]["30d"]["risk_buckets"]), 5)
        self.assertEqual(summary["horizons"]["30d"]["n_complete"], 0)
    def test_csv_load_and_duplicate_validation(self):
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "prices.csv"
            p.write_text("date,close\n2026-01-01,100\n2026-01-02,101\n")
            self.assertEqual(load_prices(p)[date(2026,1,2)], 101.0)
            p.write_text("date,close\n2026-01-01,100\n2026-01-01,101\n")
            with self.assertRaises(ValueError): load_prices(p)
if __name__ == "__main__": unittest.main()
