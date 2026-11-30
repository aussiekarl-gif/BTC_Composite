"""Build an auditable daily snapshot of the Research10 six-input score.

Uses the same public raw candidates and prior-only percentile definition as the
Streamlit Research10 page. Equal weights are the dashboard's default settings.
This is research reporting only; it does not touch Production or create signals.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from engines.research.cowen_onchain_risk import (
    build_public_raw_candidates,
    prior_only_percentile_risk,
)


COMPONENT_COLUMNS = {
    "puell_multiple": "puell_multiple_explore21",
    "mvrv": "mvrv_explore21",
    "mvrv_z_score": "mvrv_z_score_explore21",
    "transaction_fees": "transaction_fees_btc_candidate",
    "terminal_price": "price_to_terminal_price_candidate",
    "mctc": "mctc_ratio_candidate",
}
WINDOW_OBSERVATIONS = 1825
MIN_PRIOR_OBSERVATIONS = 365


def build_snapshot(data_dir: Path) -> dict:
    raw = build_public_raw_candidates(data_dir)
    component_scores = pd.DataFrame(index=raw.index)
    component_dates = {}
    for metric, column in COMPONENT_COLUMNS.items():
        if column not in raw.columns:
            component_scores[metric] = float("nan")
            component_dates[metric] = None
            continue
        values = pd.to_numeric(raw[column], errors="coerce")
        component_scores[metric] = prior_only_percentile_risk(
            values,
            window_observations=WINDOW_OBSERVATIONS,
            min_prior_observations=MIN_PRIOR_OBSERVATIONS,
            higher_is_riskier=True,
        )
        valid = component_scores[metric].dropna()
        component_dates[metric] = valid.index.max().date().isoformat() if not valid.empty else None

    complete = component_scores.dropna(subset=list(COMPONENT_COLUMNS)).copy()
    latest_raw_date = raw.index.max() if not raw.empty else None
    cdd = raw["cdd_btc_days"].dropna() if "cdd_btc_days" in raw else pd.Series(dtype=float)
    result = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        "status": "complete" if not complete.empty else "incomplete",
        "method": "Research10 six-input equal-weight research composite; prior-only 1825-observation percentile; minimum 365 prior observations",
        "weights": {metric: 1.0 for metric in COMPONENT_COLUMNS},
        "component_score_dates": component_dates,
        "latest_raw_source_date": latest_raw_date.date().isoformat() if latest_raw_date is not None else None,
        "latest_cdd_date": cdd.index.max().date().isoformat() if not cdd.empty else None,
    }
    if complete.empty:
        result["reason"] = "No date has all six valid component risk percentiles."
        result["score_date"] = None
        result["composite_risk"] = None
        result["component_risk"] = {}
    else:
        date = complete.index.max()
        row = complete.loc[date]
        result["score_date"] = date.date().isoformat()
        result["composite_risk"] = float(row.mean())
        result["component_risk"] = {key: float(row[key]) for key in COMPONENT_COLUMNS}
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path, default=Path("data"))
    parser.add_argument("--output", type=Path, default=Path("data/research10_daily_snapshot.json"))
    args = parser.parse_args()
    snapshot = build_snapshot(args.data_dir)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(snapshot, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(
        f"Research10 snapshot: status={snapshot['status']}; "
        f"score_date={snapshot['score_date']}; score={snapshot['composite_risk']}; "
        f"latest_cdd={snapshot['latest_cdd_date']}"
    )


if __name__ == "__main__":
    main()
