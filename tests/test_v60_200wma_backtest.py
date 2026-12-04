import unittest
from datetime import date, timedelta

from engines.research.v60_200wma_backtest import (
    simulate_weekly_cohort, rolling_104_week_comparison,
    summarise_matched_cohorts, validate_weekly_cohort,
)


def flat_rows(price=100_000.0, ratio=0.70, count=104):
    start = date(2020, 1, 6)
    return [
        {
            "signal_date": start + timedelta(weeks=i) - timedelta(days=1),
            "execution_date": start + timedelta(weeks=i),
            "ratio_to_200wma": ratio,
            "btc_price_aud": price,
        }
        for i in range(count)
    ]


class V60BacktestTests(unittest.TestCase):
    def test_fixed_weekly_and_dynamic_run_same_cohort(self):
        rows = flat_rows()
        fixed = simulate_weekly_cohort(rows, policy="fixed_weekly", cash_yield=0.0)
        measured = simulate_weekly_cohort(rows, policy="measured", cash_yield=0.0)
        self.assertEqual(fixed["cohort_start"], measured["cohort_start"])
        self.assertEqual(fixed["observations"], 104)
        self.assertTrue(fixed["research_only"])
        self.assertFalse(fixed["trade_executable"])

    def test_constant_price_same_spend_timing_diagnostic_is_zero(self):
        result = simulate_weekly_cohort(flat_rows(price=100_000), policy="aggressive")
        self.assertAlmostEqual(
            result["same_spend_same_count_btc_timing_uplift_pct_hindsight"], 0.0, places=8
        )


    def test_baseline_weekly_buys_have_zero_pure_timing_uplift(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        for i, row in enumerate(rows):
            row["btc_price_aud"] = 100_000.0 + i * 1_000.0
        result = simulate_weekly_cohort(rows, policy="baseline", cash_yield=0.0)
        self.assertEqual(result["buy_count"], 104)
        # Actual and uniformly spaced dates are the same (every week); only
        # actual spend amounts vary, so pure timing-only effect must be zero.
        self.assertAlmostEqual(
            result["same_actual_spend_distribution_uniform_dates_btc_timing_only_pct"],
            0.0, places=8,
        )
        # The legacy equal-buy-amount benchmark can be positive even though
        # dates are unchanged; it captures amount distribution, not timing.
        self.assertGreater(
            result["same_spend_same_count_btc_timing_uplift_pct_hindsight"], 0.0
        )

    def test_capped_early_buys_have_positive_uniform_date_timing_only_on_rising_prices(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        for i, row in enumerate(rows):
            row["btc_price_aud"] = 100_000.0 + i * 1_000.0
        result = simulate_weekly_cohort(
            rows, policy="baseline", cash_yield=0.0,
            max_cumulative_buy_spend_pct_initial_cash=50.0,
        )
        self.assertLess(result["buy_count"], 104)
        self.assertGreater(
            result["same_actual_spend_distribution_uniform_dates_btc_timing_only_pct"],
            0.0,
        )

    def test_weekly_cap_is_never_exceeded(self):
        result = simulate_weekly_cohort(
            flat_rows(price=10_000, ratio=0.70), policy="aggressive"
        )
        self.assertLessEqual(result["biggest_buy_pct_original_capital"], 5.0 + 1e-9)
        self.assertLessEqual(result["biggest_buy_aud"], 25_500.0 + 1e-6)

    def test_protected_cash_floor_is_never_spent(self):
        result = simulate_weekly_cohort(
            flat_rows(price=10_000, ratio=0.70), policy="aggressive",
            protected_cash_floor_pct_initial_cash=30.0,
        )
        self.assertGreaterEqual(
            result["cash_remaining_aud"], result["protected_cash_floor_aud"] - 1e-6
        )

    def test_weekly_gaps_are_rejected(self):
        rows = flat_rows()
        rows[50]["execution_date"] += timedelta(days=1)
        with self.assertRaisesRegex(ValueError, "strictly prior Sunday|missing or irregular"):
            validate_weekly_cohort(rows)

    def test_rolling_comparison_is_matched_and_reports_overlap(self):
        rows = flat_rows(count=106)
        results = rolling_104_week_comparison(
            rows, floors_pct=(0.0,), threshold_sets=("20_25_30", "10_15_20")
        )
        self.assertEqual(len(results), 3 * 8)
        summary = summarise_matched_cohorts(results)
        self.assertEqual(len(summary), 8)
        self.assertTrue(all(x["overlapping_cohorts_not_independent"] for x in summary))


    def test_cumulative_spend_cap_preserves_unspent_cash(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        capped = simulate_weekly_cohort(
            rows, policy="measured",
            max_cumulative_buy_spend_pct_initial_cash=50.0,
        )
        self.assertLessEqual(capped["total_buy_spend_aud"], 150_450.0 + 1e-6)
        self.assertLessEqual(capped["biggest_buy_pct_original_capital"], 5.0 + 1e-9)
        self.assertAlmostEqual(capped["max_cumulative_buy_budget_aud"], 150_450.0)
        self.assertAlmostEqual(
            capped["cumulative_buy_budget_remaining_aud"],
            150_450.0 - capped["total_buy_spend_aud"],
        )

    def test_cumulative_cap_and_protected_reserve_are_independent(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        result = simulate_weekly_cohort(
            rows, policy="aggressive",
            protected_cash_floor_pct_initial_cash=30.0,
            max_cumulative_buy_spend_pct_initial_cash=50.0,
        )
        self.assertLessEqual(result["total_buy_spend_aud"], 150_450.0 + 1e-6)
        self.assertGreaterEqual(
            result["cash_remaining_aud"], result["protected_cash_floor_aud"] - 1e-6
        )

    def test_invalid_cumulative_spend_cap_fails_closed(self):
        with self.assertRaises(ValueError):
            simulate_weekly_cohort(
                flat_rows(), policy="measured",
                max_cumulative_buy_spend_pct_initial_cash=101.0,
            )


    def test_dynamic_allocation_scale_changes_only_dynamic_spend(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        fixed_default = simulate_weekly_cohort(rows, policy="fixed_weekly", cash_yield=0.0)
        fixed_scaled = simulate_weekly_cohort(
            rows, policy="fixed_weekly", dynamic_allocation_scale=0.5, cash_yield=0.0
        )
        measured_default = simulate_weekly_cohort(rows, policy="measured", cash_yield=0.0)
        measured_half = simulate_weekly_cohort(
            rows, policy="measured", dynamic_allocation_scale=0.5, cash_yield=0.0
        )
        measured_one_half = simulate_weekly_cohort(
            rows, policy="measured", dynamic_allocation_scale=1.5, cash_yield=0.0
        )
        self.assertAlmostEqual(fixed_default["total_buy_spend_aud"], fixed_scaled["total_buy_spend_aud"])
        self.assertAlmostEqual(measured_half["dynamic_allocation_scale"], 0.5)
        self.assertLess(measured_half["total_buy_spend_aud"], measured_default["total_buy_spend_aud"])
        self.assertGreater(measured_one_half["total_buy_spend_aud"], measured_default["total_buy_spend_aud"])

    def test_zero_dynamic_allocation_is_valid_cash_waiting_control(self):
        rows = flat_rows(price=100_000, ratio=0.70)
        fixed = simulate_weekly_cohort(rows, policy="fixed_weekly", cash_yield=0.0)
        zero = simulate_weekly_cohort(rows, policy="measured", dynamic_allocation_scale=0.0, cash_yield=0.0)
        self.assertEqual(zero["total_buy_spend_aud"], 0.0)
        self.assertEqual(zero["buy_count"], 0)
        self.assertLess(zero["btc_held"], fixed["btc_held"])
        self.assertAlmostEqual(zero["dynamic_allocation_scale"], 0.0)
        self.assertTrue(zero["research_only"])

    def test_invalid_dynamic_allocation_scale_fails_closed(self):
        for scale in (-0.1, 3.01, float("nan")):
            with self.subTest(scale=scale):
                with self.assertRaises(ValueError):
                    simulate_weekly_cohort(
                        flat_rows(), policy="measured", dynamic_allocation_scale=scale
                    )

    def test_invalid_inputs_fail_closed(self):
        rows = flat_rows()
        rows[3]["ratio_to_200wma"] = 0
        with self.assertRaises(ValueError):
            simulate_weekly_cohort(rows, policy="measured")
        with self.assertRaises(ValueError):
            simulate_weekly_cohort(flat_rows(), policy="v59")


if __name__ == "__main__":
    unittest.main()
