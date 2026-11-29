"""Generate V6.0 matched 104-week non-overlapping cohort research evidence.

Complements the rolling report. Cohorts are anchored at the first eligible
execution week and advanced by exactly 104 weeks. Research-only.
"""
from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

import pandas as pd

from engines.research.v60_historical_report import (
    assign_validation_split,
    fetch_usd_per_aud,
    load_btc_daily,
)
from engines.research.v60_200wma_backtest import (
    COHORT_WEEKS,
    build_weekly_execution_rows,
    rolling_104_week_comparison,
    validate_weekly_cohort,
)
from engines.research.v60_200wma_policy import THRESHOLD_SETS

CASH_YIELDS = (0.0, 0.05)
CASH_FLOORS = (0.0, 10.0, 20.0, 30.0)


def non_overlapping_cohorts(rows: list[dict], *, stride_weeks: int = COHORT_WEEKS) -> list[list[dict]]:
    """Return complete disjoint cohorts; exclude an incomplete trailing window."""
    if stride_weeks < COHORT_WEEKS:
        raise ValueError("Stride must be at least 104 weeks to prevent overlap")
    cohorts = []
    for start in range(0, len(rows) - COHORT_WEEKS + 1, stride_weeks):
        cohort = rows[start:start + COHORT_WEEKS]
        validate_weekly_cohort(cohort)
        cohorts.append(cohort)
    return cohorts


def summarise_nonoverlapping(results: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(results)
    if frame.empty:
        raise ValueError("No non-overlapping cohort results were generated")
    frame["split"] = frame.apply(lambda row: assign_validation_split(row.to_dict()), axis=1)
    frame = frame.loc[frame["split"].isin(("train", "holdout"))].copy()
    group_cols = ["split", "cash_yield", "protected_cash_floor_pct_initial_cash", "threshold_set", "policy"]
    rows = []
    for (split, yield_rate, floor, threshold_set, policy), group in frame.groupby(group_cols):
        matched = []
        if policy != "fixed_weekly":
            for row in group.itertuples(index=False):
                peer = frame.loc[
                    (frame["cohort_start"] == row.cohort_start)
                    & (frame["cash_yield"] == yield_rate)
                    & (frame["protected_cash_floor_pct_initial_cash"] == floor)
                    & (frame["policy"] == "fixed_weekly")
                ]
                if peer.empty:
                    raise ValueError(f"Missing fixed weekly peer for cohort {row.cohort_start}")
                benchmark = peer.iloc[0]
                matched.append({
                    "equity_uplift_pct": 100.0 * (row.final_equity_aud / benchmark["final_equity_aud"] - 1.0),
                    "btc_uplift_pct": 100.0 * (row.btc_held / benchmark["btc_held"] - 1.0),
                    "equity_win": row.final_equity_aud > benchmark["final_equity_aud"],
                    "btc_win": row.btc_held > benchmark["btc_held"],
                })
        rows.append({
            "split": split,
            "cash_yield_annual_pct": 100.0 * float(yield_rate),
            "protected_cash_floor_pct_initial_cash": float(floor),
            "policy": policy,
            "threshold_set": threshold_set,
            "cohort_count": len(group),
            "cohort_start_dates": ";".join(group["cohort_start"].astype(str)),
            "cohort_end_dates": ";".join(group["cohort_end"].astype(str)),
            "median_final_equity_aud": float(group["final_equity_aud"].median()),
            "median_btc_held": float(group["btc_held"].median()),
            "median_cash_remaining_aud": float(group["cash_remaining_aud"].median()),
            "median_total_buy_spend_aud": float(group["total_buy_spend_aud"].median()),
            "median_buy_count": float(group["buy_count"].median()),
            "median_max_drawdown_pct": float(group["max_drawdown_pct"].median()),
            "median_final_equity_uplift_vs_fixed_weekly_pct": (
                float(pd.Series([m["equity_uplift_pct"] for m in matched]).median()) if matched else 0.0
            ),
            "median_btc_uplift_vs_fixed_weekly_pct": (
                float(pd.Series([m["btc_uplift_pct"] for m in matched]).median()) if matched else 0.0
            ),
            "cohort_win_rate_final_equity_vs_fixed_weekly_pct": (
                100.0 * sum(m["equity_win"] for m in matched) / len(matched) if matched else 0.0
            ),
            "cohort_win_rate_btc_vs_fixed_weekly_pct": (
                100.0 * sum(m["btc_win"] for m in matched) / len(matched) if matched else 0.0
            ),
            "cohorts_overlapping": False,
            "interpretation": "Non-overlapping descriptive cohorts; small sample and regime dependence remain",
        })
    return pd.DataFrame(rows).sort_values(\n        ["split", "cash_yield_annual_pct", "protected_cash_floor_pct_initial_cash", "threshold_set", "policy"]\n    ).reset_index(drop=True)


def build_report(output_dir: Path) -> dict:
    btc, btc_hash, btc_end = load_btc_daily()
    fx_start = date(2016, 1, 1)
    fx_end = pd.Timestamp(btc.index[-1]).date()
    fx, fx_hash = fetch_usd_per_aud(fx_start, fx_end)
    weekly = build_weekly_execution_rows(btc, fx, first_execution_date=date(2017, 1, 1))
    cohorts = non_overlapping_cohorts(weekly)
    results = []
    for cohort in cohorts:
        for cash_yield in CASH_YIELDS:
            cohort_results = rolling_104_week_comparison(
                cohort, floors_pct=CASH_FLOORS, cash_yield=cash_yield,
                threshold_sets=tuple(THRESHOLD_SETS),
            )
            for result in cohort_results:
                result["cash_yield"] = cash_yield
                result["split"] = assign_validation_split(result)
                results.append(result)
    cohort_frame = pd.DataFrame(results)
    summary_frame = summarise_nonoverlapping(results)
    output_dir.mkdir(parents=True, exist_ok=True)
    raw_path = output_dir / "v60_nonoverlapping_104_week_cohorts.csv"
    summary_path = output_dir / "v60_nonoverlapping_train_holdout_summary.csv"
    metadata_path = output_dir / "v60_nonoverlapping_metadata.json"
    cohort_frame.to_csv(raw_path, index=False)
    summary_frame.to_csv(summary_path, index=False)
    metadata = {
        "model_version": "V6.0",
        "report_type": "non_overlapping_104_week_cohorts",
        "research_only": True,
        "trade_executable": False,
        "btc_source_file": "data/mvrv_z_score_2026-10-06T21-46-14.csv",
        "btc_sha256": btc_hash,
        "btc_last_observation": btc_end,
        "btc_source_vintage_caveat": "October 2026 historical export; not point-in-time vintage and may contain revisions",
        "fx_source": "Frankfurter historical rates, USD/AUD inverted to USD per AUD",
        "fx_sha256": fx_hash,
        "execution_proxy": "Next Monday BTC/USD daily close converted using latest FX on or before signal Sunday; not ASX:IBIT execution",
        "cohort_length_weeks": COHORT_WEEKS,
        "cohort_stride_weeks": COHORT_WEEKS,
        "cohort_anchor": "First eligible weekly execution row on or after 2017-01-01",
        "incomplete_tail_weeks_excluded": True,
        "split_rule": "Same chronological train/bridge/holdout split as existing report; spanning cohorts excluded",
        "cash_yield_scenarios": list(CASH_YIELDS),
        "protected_cash_floors_pct": list(CASH_FLOORS),
        "threshold_sets": {name: list(values) for name, values in THRESHOLD_SETS.items()},
        "assumptions_inherited": "Capital A$510k; initial BTC fraction 41%; 0.25% annual BTC drag; 0.3% buy friction; $3 fee; 5% original capital weekly cap",
        "limitations": [
            "Non-overlap removes adjacent cohort duplication but does not make market regimes independent",
            "Small cohort count limits inference and confidence",
            "BTC historical dataset may contain retrospective revisions",
            "Spot BTC/AUD proxy is not actual ASX:IBIT fill price",
            "Cash yield is gross and not tax-adjusted",
            "Tax, personal cashflows, ETF premium/discount and market impact not modelled",
        ],
        "cohort_count": len(cohorts),
        "result_rows": len(cohort_frame),
        "summary_rows": len(summary_frame),
        "files": [raw_path.name, summary_path.name, metadata_path.name],
    }
    metadata_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default="artifacts/v60_nonoverlapping")
    args = parser.parse_args()
    print(json.dumps(build_report(Path(args.output_dir)), indent=2))


if __name__ == "__main__":
    main()
