import unittest
from datetime import date, timedelta

from engines.research.v60_nonoverlapping_report import (
    non_overlapping_cohorts, summarise_nonoverlapping,
)


def weekly_rows(n):
    start = date(2017, 1, 2)  # Monday execution date
    rows = []
    for i in range(n):
        execution = start + timedelta(days=7 * i)
        signal = execution - timedelta(days=1)
        rows.append({
            "execution_date": execution,
            "signal_date": signal,
            "ratio_to_200wma": 0.85,
            "btc_price_aud": 50_000 + i,
        })
    return rows


class V60NonOverlappingReportTests(unittest.TestCase):
    def test_cohorts_are_disjoint_and_stride_104_weeks(self):
        cohorts = non_overlapping_cohorts(weekly_rows(104 * 3 + 20))
        self.assertEqual(len(cohorts), 3)
        self.assertTrue(all(len(c) == 104 for c in cohorts))
        for a, b in zip(cohorts, cohorts[1:]):
            self.assertEqual((b[0]["execution_date"] - a[0]["execution_date"]).days, 104 * 7)
            self.assertLess(a[-1]["execution_date"], b[0]["execution_date"])

    def test_incomplete_tail_is_discarded(self):
        self.assertEqual(len(non_overlapping_cohorts(weekly_rows(207))), 1)

    def test_stride_less_than_cohort_length_rejected(self):
        with self.assertRaises(ValueError):
            non_overlapping_cohorts(weekly_rows(208), stride_weeks=52)

    def test_matched_summary_compares_nonoverlapping_policy_with_fixed(self):
        common = {
            "cohort_start": "2022-01-03",
            "cohort_end": "2024-12-30",
            "cash_yield": 0.05,
            "protected_cash_floor_pct_initial_cash": 10.0,
            "threshold_set": "none",
            "cash_remaining_aud": 100_000.0,
            "total_buy_spend_aud": 200_000.0,
            "buy_count": 30,
            "max_drawdown_pct": -15.0,
        }
        rows = [
            {**common, "policy": "fixed_weekly", "final_equity_aud": 600_000.0, "btc_held": 5.0},
            {**common, "policy": "measured", "threshold_set": "20_25_30",
             "final_equity_aud": 630_000.0, "btc_held": 5.5},
        ]
        summary = summarise_nonoverlapping(rows)
        measured = summary.loc[summary["policy"] == "measured"].iloc[0]
        self.assertFalse(measured["cohorts_overlapping"])
        self.assertEqual(measured["cohort_count"], 1)
        self.assertAlmostEqual(measured["median_final_equity_uplift_vs_fixed_weekly_pct"], 5.0)
        self.assertAlmostEqual(measured["median_btc_uplift_vs_fixed_weekly_pct"], 10.0)
        self.assertEqual(measured["cohort_win_rate_btc_vs_fixed_weekly_pct"], 100.0)


if __name__ == "__main__":
    unittest.main()
