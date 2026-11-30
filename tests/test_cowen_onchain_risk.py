import unittest

import numpy as np
import pandas as pd

from engines.research.cowen_onchain_risk import (
    ACTIVE_METRICS,
    build_seven_metric_composite,
    build_six_metric_research_composite,
    calculate_terminal_price,
    prior_only_percentile_risk,
)


class CowenOnchainRiskTests(unittest.TestCase):
    def test_percentile_uses_only_prior_observations(self):
        idx = pd.date_range("2020-01-01", periods=6, freq="D", tz="UTC")
        values = pd.Series([1, 2, 3, 4, 5, 100], index=idx)
        result = prior_only_percentile_risk(
            values, window_observations=5, min_prior_observations=5,
            higher_is_riskier=True,
        )
        self.assertTrue(np.isnan(result.iloc[4]))
        self.assertEqual(result.iloc[5], 1.0)

    def test_lower_is_riskier_inverts_percentile(self):
        idx = pd.date_range("2020-01-01", periods=4, freq="D", tz="UTC")
        values = pd.Series([1, 2, 3, 0], index=idx)
        high = prior_only_percentile_risk(
            values, window_observations=3, min_prior_observations=3,
            higher_is_riskier=True,
        )
        low = prior_only_percentile_risk(
            values, window_observations=3, min_prior_observations=3,
            higher_is_riskier=False,
        )
        self.assertEqual(high.iloc[-1], 0.0)
        self.assertEqual(low.iloc[-1], 1.0)

    def test_six_of_seven_never_becomes_composite(self):
        idx = pd.date_range("2020-01-01", periods=2, freq="D", tz="UTC")
        frame = pd.DataFrame(0.5, index=idx, columns=ACTIVE_METRICS)
        frame.loc[idx[-1], "mctc_miner"] = np.nan
        result = build_seven_metric_composite(frame)
        self.assertTrue(np.isnan(result.loc[idx[-1], "composite_risk"]))
        self.assertEqual(result.loc[idx[-1], "available_component_count"], 6)
        self.assertEqual(result.loc[idx[-1], "status"], "INCOMPLETE — NOT INVESTABLE")
        self.assertEqual(result.loc[idx[-1], "partial_mean_diagnostic_only"], 0.5)

    def test_seven_of_seven_returns_equal_weight_mean(self):
        idx = pd.date_range("2020-01-01", periods=1, freq="D", tz="UTC")
        frame = pd.DataFrame([[0, .1, .2, .3, .4, .5, .6]], index=idx,
                             columns=ACTIVE_METRICS)
        result = build_seven_metric_composite(frame)
        self.assertAlmostEqual(result.iloc[0]["composite_risk"], .3)
        self.assertEqual(result.iloc[0]["status"], "COMPLETE — RESEARCH ONLY")

    def test_rejects_unsorted_or_duplicate_dates(self):
        idx = pd.to_datetime(["2020-01-02", "2020-01-01"], utc=True)
        values = pd.Series([1, 2], index=idx)
        with self.assertRaises(ValueError):
            prior_only_percentile_risk(
                values, window_observations=2, min_prior_observations=2,
                higher_is_riskier=True,
            )


    def test_existing_raw_candidates_preserve_missing_and_provenance_labels(self):
        import tempfile
        from pathlib import Path
        from engines.research.cowen_onchain_risk import build_existing_raw_candidates

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dates = pd.date_range("2020-01-01", periods=366, freq="D", tz="UTC")
            ts = (dates.view("int64") // 10**6).astype("int64")
            pd.DataFrame({
                "timestamp": ts,
                "Miner Revenue: Total (Daily)": np.arange(1, 367, dtype=float),
            }).to_csv(root / "miner_revenue_total_daily__2026-10-07T21-26-46.csv", index=False)
            pd.DataFrame({
                "timestamp": ts,
                "Price": np.full(366, 20.0),
                "Realized Price": np.full(366, 10.0),
            }).to_csv(root / "planb_realized_prices_2026-10-07T21-19-48.csv", index=False)
            pd.DataFrame({
                "timestamp": ts,
                "MVRV Z-Score": np.linspace(-1, 2, 366),
            }).to_csv(root / "mvrv_z_score_2026-10-06T21-46-14.csv", index=False)

            candidates = build_existing_raw_candidates(root)
            self.assertTrue(np.isnan(candidates["puell_multiple_candidate"].iloc[363]))
            self.assertTrue(np.isfinite(candidates["puell_multiple_candidate"].iloc[364]))
            self.assertTrue(np.isfinite(candidates["puell_multiple_candidate"].iloc[365]))
            self.assertAlmostEqual(candidates["mvrv_planb_realized_price_proxy"].iloc[-1], 2.0)
            self.assertAlmostEqual(candidates["mvrv_z_score_provider_export"].iloc[-1], 2.0)
            self.assertTrue(candidates.index.is_monotonic_increasing)


    def test_terminal_price_matches_cumulative_vdd_formula(self):
        idx = pd.date_range("2020-01-01", periods=3, freq="D", tz="UTC")
        inputs = pd.DataFrame({
            "cdd_btc_days": [1.0, 2.0, 3.0],
            "price_usd": [10.0, 20.0, 30.0],
            "supply_btc": [10.0, 10.0, 10.0],
        }, index=idx)
        result = calculate_terminal_price(inputs)
        self.assertEqual(result["market_age_days"].tolist(), [1, 2, 3])
        self.assertAlmostEqual(result.iloc[-1]["cumulative_value_days_destroyed_usd"], 140.0)
        self.assertAlmostEqual(result.iloc[-1]["transferred_price_usd"], 140.0 / 30.0)
        self.assertAlmostEqual(result.iloc[-1]["terminal_price_usd"], 21.0 * 140.0 / 30.0)
        self.assertAlmostEqual(result.iloc[-1]["price_to_terminal_price"], 30.0 / (21.0 * 140.0 / 30.0))

    def test_terminal_price_rejects_missing_or_gapped_daily_inputs(self):
        idx = pd.date_range("2020-01-01", periods=3, freq="D", tz="UTC")
        inputs = pd.DataFrame({
            "cdd_btc_days": [1.0, 2.0, 3.0],
            "price_usd": [10.0, 20.0, 30.0],
            "supply_btc": [10.0, 10.0, 10.0],
        }, index=idx)
        missing = inputs.copy()
        missing.loc[idx[1], "cdd_btc_days"] = np.nan
        with self.assertRaises(ValueError):
            calculate_terminal_price(missing)
        gapped = inputs.iloc[[0, 2]]
        with self.assertRaises(ValueError):
            calculate_terminal_price(gapped)


    def test_public_candidates_prefer_explore21_and_keep_coinmetrics_crosscheck(self):
        import tempfile
        from pathlib import Path
        from engines.research.cowen_onchain_risk import build_existing_raw_candidates

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "research" / "cowen_onchain"
            explore = target / "explore21"
            explore.mkdir(parents=True)
            dates = pd.date_range("2020-01-01", periods=370, freq="D", tz="UTC")
            date_text = dates.strftime("%Y-%m-%d")
            pd.DataFrame({
                "date_utc": date_text,
                "puell_multiple": np.linspace(0.5, 1.5, len(dates)),
                "issuance_btc": np.ones(len(dates)),
                "issuance_usd": np.ones(len(dates)) * 100,
                "issuance_usd_365d_avg": np.ones(len(dates)) * 90,
                "btc_close_usd": np.ones(len(dates)) * 10000,
            }).to_csv(explore / "bitcoin-puell-multiple.csv", index=False)
            pd.DataFrame({
                "date_utc": date_text,
                "mvrv_ratio": np.linspace(0.8, 1.2, len(dates)),
                "btc_close_usd": np.ones(len(dates)) * 10000,
            }).to_csv(explore / "bitcoin-mvrv-ratio.csv", index=False)
            pd.DataFrame({
                "date_utc": date_text,
                "mvrv_z_score": np.linspace(-1, 1, len(dates)),
                "btc_close_usd": np.ones(len(dates)) * 10000,
            }).to_csv(explore / "bitcoin-mvrv-z-score.csv", index=False)
            fee_values = np.linspace(0.5, 1.2, len(dates))
            expected_daily_revenue = 100.0 + fee_values * 10001.0
            fee_values_with_gap = fee_values.copy()
            fee_values_with_gap[100] = np.nan
            pd.DataFrame({
                "date_utc": date_text,
                "CapMVRVCur": np.linspace(0.81, 1.21, len(dates)),
                "IssTotUSD": np.ones(len(dates)) * 100,
                "PriceUSD": np.ones(len(dates)) * 10001,
                "SplyCur": np.ones(len(dates)) * 19000000,
                "RevAllTimeUSD": np.cumsum(expected_daily_revenue),
            }).to_csv(target / "coinmetrics_btc_daily_community.csv", index=False)
            pd.DataFrame({
                "date_utc": date_text,
                "fees_btc": fee_values_with_gap,
                "price_usd": np.ones(len(dates)) * 10002,
                "miners_revenue_usd": expected_daily_revenue / 10001.0 * 10002.0,
                "transactions": np.ones(len(dates)) * 1000,
            }).to_csv(target / "bitcoin_network_daily_aethereal.csv", index=False)
            pd.DataFrame({
                "date_utc": date_text,
                "cdd_btc_days": np.ones(len(dates)) * 1000,
            }).to_csv(target / "obm_cdd_btcxdays_daily.csv", index=False)
            import json
            algoros_points = [
                [date.strftime("%Y-%m-%d"), 10000.0, 1000.0]
                for date in dates[-35:]
            ]
            algoros_points.extend([
                [(dates[-1] + pd.Timedelta(days=1)).strftime("%Y-%m-%d"), 10000.0, 1001.0],
                [(dates[-1] + pd.Timedelta(days=2)).strftime("%Y-%m-%d"), 10000.0, 1002.0],
            ])
            (root / "algoroscdd.json").write_text(
                json.dumps({"name": "cdd", "points": algoros_points}),
                encoding="utf-8",
            )

            raw = build_existing_raw_candidates(root)
            self.assertAlmostEqual(raw["puell_multiple_explore21"].loc[dates[-1]], 1.5)
            self.assertAlmostEqual(raw["mvrv_explore21"].loc[dates[-1]], 1.2)
            self.assertAlmostEqual(raw["mvrv_z_score_explore21"].loc[dates[-1]], 1.0)
            self.assertAlmostEqual(
                raw.loc[dates[-1] + pd.Timedelta(days=2), "cdd_btc_days"], 1002.0
            )
            self.assertAlmostEqual(raw["mvrv_coinmetrics_crosscheck"].loc[dates[-1]], 1.21)
            self.assertAlmostEqual(raw["coinmetrics_price_usd"].loc[dates[-1]], 10001)
            self.assertAlmostEqual(raw["transaction_fees_btc_candidate"].loc[dates[-1]], 1.2)
            self.assertAlmostEqual(raw["transaction_fees_usd_coinmetrics_close"].loc[dates[-1]], 12001.2)
            expected_thermocap = expected_daily_revenue.sum()
            expected_mctc = (10001.0 * 19000000.0) / expected_thermocap
            self.assertAlmostEqual(raw["thermocap_usd_candidate"].loc[dates[-1]], expected_thermocap)
            self.assertAlmostEqual(raw["mctc_ratio_candidate"].loc[dates[-1]], expected_mctc)
            self.assertAlmostEqual(raw["mctc_ratio_coinmetrics_crosscheck"].loc[dates[-1]], expected_mctc)
            self.assertAlmostEqual(raw["thermocap_reconstruction_diff_pct"].loc[dates[-1]], 0.0, places=8)
            self.assertEqual(raw["thermocap_fee_fallback_count"].loc[dates[-1]], 1)
            self.assertTrue(np.isfinite(raw["terminal_price_usd_candidate"].loc[dates[-1]]))
            self.assertTrue(np.isfinite(raw["price_to_terminal_price_candidate"].loc[dates[-1]]))
            expected_age = (dates[-1] - pd.Timestamp("2009-01-03", tz="UTC")).days + 1
            self.assertEqual(raw["terminal_market_age_days"].loc[dates[-1]], expected_age)
            self.assertEqual(raw.index.max(), dates[-1] + pd.Timedelta(days=2))


    def test_public_fee_candidate_uses_coinmetrics_native_fees_without_aethereal(self):
        import tempfile
        from pathlib import Path
        from engines.research.cowen_onchain_risk import build_existing_raw_candidates

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            target = root / "research" / "cowen_onchain"
            explore = target / "explore21"
            explore.mkdir(parents=True)
            dates = pd.date_range("2026-11-20", periods=3, freq="D", tz="UTC")
            date_text = dates.strftime("%Y-%m-%d")
            for path, columns in (
                ("bitcoin-puell-multiple.csv", {
                    "puell_multiple": [1.0, 1.1, 1.2],
                    "issuance_btc": [1.0, 1.0, 1.0],
                    "issuance_usd": [100.0, 100.0, 100.0],
                    "issuance_usd_365d_avg": [90.0, 90.0, 90.0],
                    "btc_close_usd": [10000.0, 10100.0, 10200.0],
                }),
                ("bitcoin-mvrv-ratio.csv", {
                    "mvrv_ratio": [1.0, 1.1, 1.2],
                    "btc_close_usd": [10000.0, 10100.0, 10200.0],
                }),
                ("bitcoin-mvrv-z-score.csv", {
                    "mvrv_z_score": [0.0, 0.1, 0.2],
                    "btc_close_usd": [10000.0, 10100.0, 10200.0],
                }),
            ):
                pd.DataFrame({"date_utc": date_text, **columns}).to_csv(
                    explore / path, index=False
                )
            fee_values = [2.0, 2.5, 3.0]
            prices = [10000.0, 10100.0, 10200.0]
            issuance = [100.0, 100.0, 100.0]
            supply = [19000000.0, 19000001.0, 19000002.0]
            pd.DataFrame({
                "date_utc": date_text,
                "CapMVRVCur": [1.0, 1.1, 1.2],
                "IssTotUSD": issuance,
                "PriceUSD": prices,
                "SplyCur": supply,
                "FeeTotNtv": fee_values,
            }).to_csv(target / "coinmetrics_btc_daily_community.csv", index=False)

            raw = build_existing_raw_candidates(root)
            self.assertEqual(
                raw["transaction_fees_btc_source"].tolist(),
                ["Coin Metrics Community"] * 3,
            )
            self.assertEqual(raw["transaction_fees_btc_candidate"].tolist(), fee_values)
            expected_thermocap = sum(
                issuance[i] + fee_values[i] * prices[i] for i in range(3)
            )
            self.assertAlmostEqual(
                raw["thermocap_usd_candidate"].iloc[-1], expected_thermocap
            )
            self.assertAlmostEqual(
                raw["mctc_ratio_candidate"].iloc[-1],
                prices[-1] * supply[-1] / expected_thermocap,
            )
            self.assertEqual(raw["thermocap_fee_fallback_count"].iloc[-1], 0)

    def test_research_10_dashboard_has_safe_runtime_guards(self):
        from pathlib import Path

        app_source = Path("engines/research/cowen_onchain_risk_app.py").read_text()
        self.assertIn("if not six_complete_now:", app_source)
        self.assertNotIn("if not complete_now:", app_source)
        self.assertNotIn("active_component_names", app_source)
        self.assertIn("minimum_weight = 0.05 if metric in", app_source)
        self.assertIn('six_composite_history["composite_risk"]', app_source)
        self.assertIn("BTC Price: %{customdata[0]}", app_source)
        self.assertIn("BTC Risk: %{customdata[1]}", app_source)
        self.assertIn("historical_risk_hover_data", app_source)
        self.assertNotIn("Six-Metric Risk: %{y:.1%}", app_source)

    def test_six_metric_research_composite_requires_all_six_and_is_separate(self):
        from engines.research.cowen_onchain_risk import SIX_METRIC_RESEARCH_SET

        dates = pd.date_range("2024-01-01", periods=3, freq="D", tz="UTC")
        scores = pd.DataFrame(0.5, index=dates, columns=SIX_METRIC_RESEARCH_SET)
        scores.loc[dates[1], "mctc"] = np.nan
        result = build_six_metric_research_composite(scores)
        self.assertAlmostEqual(result.loc[dates[0], "composite_risk"], 0.5)
        self.assertTrue(np.isnan(result.loc[dates[1], "composite_risk"]))
        self.assertEqual(result.loc[dates[1], "available_component_count"], 5)
        self.assertEqual(result.loc[dates[0], "status"], "COMPLETE — SIX-METRIC RESEARCH ONLY")


    def test_research_10_gauge_has_value_driven_needle_and_pivot(self):
        from pathlib import Path

        app_source = Path("engines/research/cowen_onchain_risk_app.py").read_text()
        self.assertIn("def _gauge_needle_endpoint(value, *, center=(0.5, 0.007), radius=0.70):", app_source)
        self.assertIn("needle_x, needle_y = _gauge_needle_endpoint(value)", app_source)
        self.assertIn("value=float(value)", app_source)
        self.assertIn("_risk_gauge(latest_total,", app_source)
        self.assertIn("bounded = float(np.clip(value, 0.0, 1.0))", app_source)
        self.assertIn("horizontal_scale = 0.233", app_source)
        self.assertIn("vertical_scale = 1.357", app_source)
        self.assertIn('type="line", xref="paper", yref="paper"', app_source)
        self.assertIn('type="circle", xref="paper", yref="paper"', app_source)
        self.assertIn('"bar": {"color": "#050505", "thickness": .01}', app_source)
        self.assertIn('"tickvals": [0, .1, .2, .3, .4, .5, .6, .7, .8, .9, 1]', app_source)
        self.assertIn('"1.0"]', app_source)

    def test_research_10_dashboard_renders_single_summary_gauge(self):
        from pathlib import Path

        app_source = Path("engines/research/cowen_onchain_risk_app.py").read_text()
        self.assertIn("def _risk_gauge(value, title, *, height=220, available=True):", app_source)
        self.assertIn('mode="gauge+number" if available else "gauge"', app_source)
        self.assertIn("if six_complete_now:", app_source)
        self.assertIn("INCOMPLETE — 6 inputs required", app_source)
        self.assertIn("Research 10 — Summary Risk Gauge", app_source)
        # Regression guard: render the gauge inline, without deferred placeholders.
        gauge_render = app_source.index('st.subheader("Research 10 — Summary Risk Gauge")')
        controls_render = app_source.index("control1, control2, control3")
        components_render = app_source.index('st.subheader("Historical risk components")')
        self.assertLess(gauge_render, components_render)
        self.assertLess(gauge_render, controls_render)
        self.assertIn('with st.expander("Experimental component weights", expanded=False):', app_source)
        self.assertNotIn("summary_gauge_slot", app_source)
        self.assertIn("Gauge-rendering revision #449 • Research-only", app_source)
        gauge_section = app_source.split('st.subheader("Research 10 — Summary Risk Gauge")', 1)[1].split("control1, control2, control3", 1)[0]
        self.assertEqual(gauge_section.count("_risk_gauge("), 2)
        self.assertNotIn("gauge_metrics =", gauge_section)
        self.assertNotIn("gauge_cols =", gauge_section)
        self.assertIn("Puell Multiple", app_source)
        self.assertIn("Transaction Fees", app_source)
        self.assertIn("Terminal Price", app_source)
        self.assertIn("MCTC", app_source)
        self.assertIn("import plotly.graph_objects as go", app_source)

    def test_research10_daily_snapshot_uses_complete_six_input_score(self):
        from unittest.mock import patch
        from pathlib import Path
        from engines.research.research10_daily_snapshot import (
            COMPONENT_COLUMNS,
            build_snapshot,
        )

        dates = pd.date_range("2025-01-01", periods=400, freq="D", tz="UTC")
        raw = pd.DataFrame(index=dates)
        for offset, column in enumerate(COMPONENT_COLUMNS.values(), start=1):
            raw[column] = np.arange(len(dates), dtype=float) * offset + offset
        raw["cdd_btc_days"] = np.arange(len(dates), dtype=float)
        with patch(
            "engines.research.research10_daily_snapshot.build_public_raw_candidates",
            return_value=raw,
        ):
            snapshot = build_snapshot(Path("unused-test-data"))

        self.assertEqual(snapshot["status"], "complete")
        self.assertEqual(snapshot["score_date"], dates[-1].date().isoformat())
        self.assertEqual(set(snapshot["component_risk"]), set(COMPONENT_COLUMNS))
        self.assertTrue(0.0 <= snapshot["composite_risk"] <= 1.0)
        self.assertEqual(snapshot["latest_cdd_date"], dates[-1].date().isoformat())

    def test_research10_daily_snapshot_never_publishes_partial_score(self):
        from unittest.mock import patch
        from pathlib import Path
        from engines.research.research10_daily_snapshot import build_snapshot

        dates = pd.date_range("2025-01-01", periods=400, freq="D", tz="UTC")
        raw = pd.DataFrame(index=dates)
        raw["puell_multiple_explore21"] = np.arange(len(dates), dtype=float)
        with patch(
            "engines.research.research10_daily_snapshot.build_public_raw_candidates",
            return_value=raw,
        ):
            snapshot = build_snapshot(Path("unused-test-data"))

        self.assertEqual(snapshot["status"], "incomplete")
        self.assertIsNone(snapshot["score_date"])
        self.assertIsNone(snapshot["composite_risk"])
        self.assertEqual(snapshot["component_risk"], {})

if __name__ == "__main__":
    unittest.main()
