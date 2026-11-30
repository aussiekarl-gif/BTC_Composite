"""Research-only Research10 BTC accumulation timing horse race.

Builds the six-input daily Research10 score with strictly prior-only component
percentiles, then compares predeclared score-gated weekly buys against fixed
weekly DCA and the existing V5.9 WF risk policy on identical BTC/AUD execution
dates. This is not an ASX:IBIT execution backtest and cannot authorize trades.
"""
from __future__ import annotations

import json
import math
from datetime import date, timedelta, datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from engines.research import research_model as model
from engines.research import v59_causal_timing_horse_race as base
from engines.research.cowen_onchain_risk import (
    build_public_raw_candidates, prior_only_percentile_risk,
    build_six_metric_research_composite, SIX_METRIC_RESEARCH_SET,
)
from engines.research.v59_live_signal_snapshot import live_risk_params

CAPITAL_AUD = 510_000.0
COMPONENT_COLUMNS = {
    "puell_multiple": "puell_multiple_explore21",
    "mvrv": "mvrv_explore21",
    "mvrv_z_score": "mvrv_z_score_explore21",
    "transaction_fees": "transaction_fees_btc_candidate",
    "terminal_price": "price_to_terminal_price_candidate",
    "mctc": "mctc_ratio_candidate",
}


def build_research10_history(data_dir: Path) -> pd.DataFrame:
    raw = build_public_raw_candidates(data_dir)
    component = pd.DataFrame(index=raw.index)
    for metric, column in COMPONENT_COLUMNS.items():
        values = (pd.to_numeric(raw[column], errors="coerce")
                  if column in raw else pd.Series(np.nan, index=raw.index))
        component[metric] = prior_only_percentile_risk(
            values, window_observations=1825, min_prior_observations=365,
            higher_is_riskier=True,
        )
    composite = build_six_metric_research_composite(component)
    out = component.copy()
    out["research10_risk"] = composite["composite_risk"]
    return out


def build_matched_weekly_rows(data_dir: Path) -> list[dict]:
    now = datetime.now(timezone.utc)
    start = model.RESEARCH_PL_HISTORY_START.to_pydatetime()
    btc = model.fetch_btc_history(start, now)
    fx = model.fetch_aud_usd_rates(start, now)
    if btc is None or btc.empty or fx is None or fx.empty:
        raise RuntimeError("BTC or historical AUD/USD unavailable; no synthetic FX fallback")
    btc = btc.copy()
    btc.index = pd.to_datetime(btc.index, utc=True).floor("D")
    if "price" not in btc:
        raise RuntimeError("BTC history missing canonical price column")
    btc["price"] = pd.to_numeric(btc["price"], errors="coerce")
    if btc.index.has_duplicates or not btc.index.is_monotonic_increasing:
        raise RuntimeError("BTC dates must be unique and sorted")
    fx = pd.to_numeric(fx, errors="coerce").dropna()
    fx.index = pd.to_datetime(fx.index, utc=True).floor("D")
    if fx.index.has_duplicates or not fx.gt(0).all():
        raise RuntimeError("FX dates must be unique with positive rates")

    r10 = build_research10_history(data_dir)
    r10.index = pd.to_datetime(r10.index, utc=True).floor("D")
    priced = model.merge_bgeometrics(btc, pd.DataFrame())
    v59 = model.add_risk_indicators(priced, "Research WF Power Law", live_risk_params())
    rows = []
    for monday in btc.index:
        if monday.weekday() != 0 or monday.date() < date(2017, 1, 1):
            continue
        sunday = monday - pd.Timedelta(days=1)
        if sunday not in btc.index or sunday not in r10.index or sunday not in v59.index:
            continue
        risk10 = r10.at[sunday, "research10_risk"]
        risk59 = v59.at[sunday, "risk_score"] if "risk_score" in v59 else np.nan
        price_usd = float(btc.at[monday, "price"])
        risk59_source = str(v59.at[sunday, "risk_score_source"]) if "risk_score_source" in v59 else ""
        if not (np.isfinite(risk10) and 0 <= risk10 <= 1 and
                np.isfinite(risk59) and 0 <= risk59 <= 1 and
                risk59_source == "Walk-forward Power Law" and
                np.isfinite(price_usd) and price_usd > 0):
            continue
        fx_pos = fx.index.searchsorted(sunday, side="right") - 1
        if fx_pos < 0:
            continue
        fx_day = fx.index[fx_pos]
        usd_per_aud = float(fx.iloc[fx_pos])
        if not (0 <= (monday - fx_day).days <= 5 and math.isfinite(usd_per_aud) and usd_per_aud > 0):
            continue
        row = {
            "date": monday.date(), "signal_date": sunday.date(),
            "btc_price_aud": price_usd / usd_per_aud,
            "risk10": float(risk10),
            "risk_score": float(risk59) if np.isfinite(risk59) else float("nan"),
            "risk_score_source": risk59_source,
        }
        rows.append(row)
    if len(rows) < 104:
        raise RuntimeError(f"Insufficient matched weekly observations: {len(rows)}")
    return rows


def research10_weight(row: dict, policy: str) -> float:
    risk = float(row["risk10"])
    if not math.isfinite(risk) or not 0 <= risk <= 1:
        return 0.0
    if policy == "r10_3x_le_020":
        return 3.0 if risk <= 0.20 else 0.0
    if policy == "r10_1x_le_050":
        return 1.0 if risk <= 0.50 else 0.0
    if policy == "r10_tiered_3_2_1":
        return 3.0 if risk <= 0.20 else 2.0 if risk <= 0.35 else 1.0 if risk <= 0.50 else 0.0
    raise ValueError(f"Unknown Research10 policy: {policy}")


def evaluate(rows: list[dict]) -> dict:
    windows = base.cohort_windows(rows)
    policies = ("fixed_weekly_1x", "v59_risk_3x_le_020",
                "r10_3x_le_020", "r10_1x_le_050", "r10_tiered_3_2_1")
    trials = []
    for window in windows:
        for policy in policies:
            if policy == "fixed_weekly_1x":
                result = base.simulate(window["rows"], policy="plain_1x",
                    cash_yield=0.05, reserve_fraction=0.0, capital=CAPITAL_AUD,
                    review_date=window["review_date"])
            elif policy == "v59_risk_3x_le_020":
                result = base.simulate(window["rows"], policy="risk_3x_risk_le_020",
                    cash_yield=0.05, reserve_fraction=0.0, capital=CAPITAL_AUD,
                    review_date=window["review_date"])
            else:
                result = base.simulate(window["rows"], policy="plain_1x",
                    cash_yield=0.05, reserve_fraction=0.0, capital=CAPITAL_AUD,
                    review_date=window["review_date"],
                    weight_fn=lambda row, p=policy: research10_weight(row, p))
            trials.append({k: window[k] for k in ("anchor", "start", "end", "split")} |
                          {"policy": policy} | result)
    controls = {(x["anchor"], x["policy"]): x for x in trials}
    for row in trials:
        benchmark = controls[(row["anchor"], "fixed_weekly_1x")]
        row["equity_uplift_vs_fixed_dca_pct"] = 100 * (row["equity_aud"] / benchmark["equity_aud"] - 1)
        row["btc_equiv_uplift_vs_fixed_dca_pct"] = 100 * (
            row["terminal_btc_equivalent"] / benchmark["terminal_btc_equivalent"] - 1)
    summary = []
    for split in ("TRAIN", "HISTORICAL_HOLDOUT"):
        for policy in policies:
            selected = [x for x in trials if x["split"] == split and x["policy"] == policy]
            if not selected:
                continue
            summary.append({
                "split": split, "policy": policy, "cohorts": len(selected),
                "median_equity_uplift_vs_fixed_dca_pct": float(np.median([x["equity_uplift_vs_fixed_dca_pct"] for x in selected])),
                "worst_equity_uplift_vs_fixed_dca_pct": float(min(x["equity_uplift_vs_fixed_dca_pct"] for x in selected)),
                "median_btc_equiv_uplift_vs_fixed_dca_pct": float(np.median([x["btc_equiv_uplift_vs_fixed_dca_pct"] for x in selected])),
                "win_fraction_vs_fixed_dca": float(np.mean([x["equity_uplift_vs_fixed_dca_pct"] > 0 for x in selected])),
                "median_cash_remaining_aud": float(np.median([x["cash_aud"] for x in selected])),
                "median_deployed_fraction": float(np.median([x["deployed_fraction_of_initial"] for x in selected])),
                "median_drawdown_pct": float(np.median([x["drawdown_pct"] for x in selected])),
            })
    return {
        "status": "RESEARCH_ONLY_RETROSPECTIVE_NOT_PROVIDER_VINTAGE_VERIFIED",
        "no_promotion_or_trade_authorisation": True,
        "score": "Six-input Research10, equal-weight, prior-only 1825-observation percentiles, minimum 365 prior observations",
        "signal_timing": "Sunday UTC close score; next Monday BTC/AUD spot close proxy",
        "execution_instrument": "BTC/AUD spot proxy; not historical ASX:IBIT fills",
        "assumptions": {"capital_aud": CAPITAL_AUD, "weekly_cap_pct_initial": 5,
                        "buy_friction": base.VARIABLE_BUY_FRICTION,
                        "fixed_fee_aud": base.FIXED_FEE_AUD,
                        "annual_cash_yield": 0.05,
                        "annual_etf_drag": base.ANNUAL_ETF_DRAG,
                        "reserve_fraction": 0.0, "horizon_weeks": base.WEEKS},
        "matched_weekly_rows": len(rows),
        "first_execution": rows[0]["date"].isoformat(),
        "last_execution": rows[-1]["date"].isoformat(),
        "completed_cohorts": len(windows),
        "policy_definitions": {
            "fixed_weekly_1x": "Unconditional weekly DCA",
            "v59_risk_3x_le_020": "Existing V5.9 comparator: 3x only when V5.9 WF risk <=0.20",
            "r10_3x_le_020": "Research10: 3x only when risk <=0.20, zero otherwise",
            "r10_1x_le_050": "Research10: 1x when risk <=0.50, zero otherwise",
            "r10_tiered_3_2_1": "Research10: 3x <=0.20; 2x <=0.35; 1x <=0.50; zero above",
        },
        "summary": summary, "trials": trials,
        "caveats": [
            "Research10 historical metric inputs may have revisions; provider publication vintages are not attested.",
            "Daily component risk percentiles are strictly prior-only; the current observation is excluded from its own reference window.",
            "Execution is the next Monday BTC/AUD spot close, not an executable ASX:IBIT fill or quote.",
            "Cohorts overlap and historical holdout is not a truly untouched future sample.",
            "5% cash yield and ETF drag are illustrative; actual AAA distributions, tax, spread and brokerage differ.",
            "No Production, portfolio records, automated orders or notifications are changed.",
        ],
    }


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--out", type=Path, default=Path("artifacts/research10_timing_horse_race.json"))
    args = parser.parse_args()
    try:
        rows = build_matched_weekly_rows(args.data_dir)
        report = evaluate(rows)
    except Exception as exc:
        report = {"status": "RESEARCH_RUN_BLOCKED", "error_type": type(exc).__name__,
                  "error": str(exc), "no_promotion_or_trade_authorisation": True}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, allow_nan=False, default=str) + "\n", encoding="utf-8")
    print(json.dumps({k: report.get(k) for k in ("status", "completed_cohorts",
          "matched_weekly_rows", "first_execution", "last_execution", "summary", "error")}, default=str))
    return 2 if report["status"] == "RESEARCH_RUN_BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
