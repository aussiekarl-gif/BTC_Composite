"""Validation-only Kote Charts comparison for Research10 inputs.

Fetches raw public chart series, builds independent fee / terminal-price /
thermocap-ratio candidates, and compares them with existing provider snapshots.
It never writes application data, changes scoring, or emits signals.
"""
from __future__ import annotations

import csv
import json
import math
import os
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://kotecharts.com/api/v1/public/charts/"
START = "2009-01-03"
CHART_FIELDS = {
    "fees": ("feesBtc",),
    "issuance": ("cumulativeSupplyBtc",),
    "coin-days-destroyed": ("cddBtcDays",),
    "price": ("usd",),
    "miner-revenue": ("feesBtc", "subsidyBtc"),
}
OUT = Path("kotecharts_validation")
DATA = Path("data/research/cowen_onchain")


def get_chart(chart_id: str, api_key: str) -> tuple[dict, list[dict]]:
    params = urlencode({"from": START, "granularity": "day", "limit": 10000})
    request = Request(
        BASE + chart_id + "?" + params,
        headers={"X-API-Key": api_key, "Authorization": f"Bearer {api_key}", "Accept": "application/json",
                 "User-Agent": "BTC-Composite-Research10-validation/1.0"},
    )
    with urlopen(request, timeout=60) as response:
        payload = json.load(response)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        raise RuntimeError(f"Kote {chart_id} request failed: {error.get('code', 'invalid response')}")
    data = payload.get("data") or {}
    rows = data.get("series")
    if not isinstance(rows, list) or not rows:
        raise RuntimeError(f"Kote {chart_id} returned no series")
    return data, rows


def number(value):
    try:
        result = float(value)
        return result if math.isfinite(result) else None
    except (TypeError, ValueError):
        return None


def series_map(rows, fields):
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not row.get("t"):
            continue
        day = str(row["t"])[:10]
        vals = {field: number(row.get(field)) for field in fields}
        if day in result:
            raise RuntimeError(f"Duplicate Kote date in series: {day}")
        result[day] = vals
    return result


def read_csv_map(path, date_col, value_cols):
    p = Path(path)
    if not p.exists():
        return {}
    result = {}
    with p.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            day = str(row.get(date_col, ""))[:10]
            if not day:
                continue
            result[day] = {c: number(row.get(c)) for c in value_cols}
    return result


def compare(left, right, left_field, right_field):
    pairs = [(left[d][left_field], right[d][right_field])
             for d in sorted(set(left) & set(right))
             if left[d].get(left_field) is not None
             and right[d].get(right_field) is not None]
    if not pairs:
        return {"overlap_days": 0, "mae": None, "median_abs_pct_error": None}
    abs_err = [abs(a-b) for a,b in pairs]
    pct = [abs(a-b)/abs(b)*100 for a,b in pairs if b != 0]
    pct.sort()
    return {
        "overlap_days": len(pairs),
        "first_overlap": sorted(set(left) & set(right))[0],
        "last_overlap": sorted(set(left) & set(right))[-1],
        "mae": sum(abs_err)/len(abs_err),
        "median_abs_pct_error": pct[len(pct)//2] if pct else None,
    }


def main():
    key = os.environ.get("KOTECHARTS_API", "").strip()
    if not key:
        raise SystemExit("KOTECHARTS_API secret is not configured")
    OUT.mkdir(exist_ok=True)
    fetched = {}
    meta = {}
    for chart_id, fields in CHART_FIELDS.items():
        info, rows = get_chart(chart_id, key)
        fetched[chart_id] = series_map(rows, fields)
        meta[chart_id] = {
            "rows": len(rows), "first_date": min(fetched[chart_id]),
            "last_date": max(fetched[chart_id]),
            "asOf": info.get("asOf"), "watermark": info.get("watermark"),
        }
        (OUT / f"{chart_id}.json").write_text(
            json.dumps({"chart": chart_id, "data": info}, indent=2) + "\n",
            encoding="utf-8",
        )

    # Combine independent Kote series by UTC day. Keep missing dates missing.
    all_days = sorted(set().union(*(set(x) for x in fetched.values())))
    candidate = {}
    for day in all_days:
        fee = fetched["fees"].get(day, {}).get("feesBtc")
        supply = fetched["issuance"].get(day, {}).get("cumulativeSupplyBtc")
        cdd = fetched["coin-days-destroyed"].get(day, {}).get("cddBtcDays")
        price = fetched["price"].get(day, {}).get("usd")
        rev = fetched["miner-revenue"].get(day, {})
        subsidy, miner_fees = rev.get("subsidyBtc"), rev.get("feesBtc")
        miner_revenue_usd = ((subsidy + miner_fees) * price
                             if subsidy is not None and miner_fees is not None and price is not None
                             else None)
        candidate[day] = {
            "fees_btc": fee, "supply_btc": supply, "cdd_btc_days": cdd,
            "price_usd": price, "miner_revenue_usd": miner_revenue_usd,
        }

    # Calculate terminal price and thermocap/MCTC on contiguous complete daily runs.
    cumulative_vdd = 0.0
    cumulative_thermocap = 0.0
    previous = None
    market_age = 0
    terminal_history_complete = True
    thermocap_history_complete = True
    for day in all_days:
        row = candidate[day]
        complete_terminal = all(row[k] is not None for k in
                                ("cdd_btc_days", "price_usd", "supply_btc"))
        complete_thermo = row["miner_revenue_usd"] is not None and row["supply_btc"] is not None and row["price_usd"] is not None
        if previous is not None and (date.fromisoformat(day)-date.fromisoformat(previous)).days != 1:
            # A gap invalidates cumulative values permanently; never restart history mid-series.
            terminal_history_complete = False
            thermocap_history_complete = False
        market_age = (date.fromisoformat(day)-date.fromisoformat(START)).days + 1
        if not complete_terminal:
            terminal_history_complete = False
        if terminal_history_complete:
            cumulative_vdd += row["cdd_btc_days"] * row["price_usd"]
            terminal = 21.0 * cumulative_vdd / (market_age * row["supply_btc"])
            row["price_to_terminal_price"] = row["price_usd"] / terminal if terminal else None
        else:
            row["price_to_terminal_price"] = None
        if not complete_thermo:
            thermocap_history_complete = False
        if thermocap_history_complete:
            cumulative_thermocap += row["miner_revenue_usd"]
            market_cap = row["price_usd"] * row["supply_btc"]
            row["thermocap_usd"] = cumulative_thermocap
            row["mctc_ratio"] = market_cap / cumulative_thermocap if cumulative_thermocap else None
        else:
            row["thermocap_usd"] = None
            row["mctc_ratio"] = None
        previous = day

    # Compare same-day raw candidates with existing sources; do not modify them.
    aethereal = read_csv_map(DATA / "bitcoin_network_daily_aethereal.csv",
                             "date_utc", ["fees_btc"])
    obm = read_csv_map(DATA / "obm_cdd_btcxdays_daily.csv",
                       "date_utc", ["cdd_btc_days"])
    coin = read_csv_map(DATA / "coinmetrics_btc_daily_community.csv",
                        "date_utc", ["PriceUSD", "SplyCur", "RevAllTimeUSD", "FeeTotNtv"])
    kote_fee = {d: {"value": r["fees_btc"]} for d,r in candidate.items()}
    kote_cdd = {d: {"value": r["cdd_btc_days"]} for d,r in candidate.items()}
    kote_price = {d: {"value": r["price_usd"]} for d,r in candidate.items()}
    kote_supply = {d: {"value": r["supply_btc"]} for d,r in candidate.items()}
    kote_thermocap = {d: {"value": r.get("thermocap_usd")} for d,r in candidate.items()}
    comparisons = {
        "fees_vs_aethereal": compare(kote_fee, aethereal, "value", "fees_btc"),
        "cdd_vs_open_bitcoin_metrics": compare(kote_cdd, obm, "value", "cdd_btc_days"),
        "price_vs_coinmetrics": compare(kote_price, coin, "value", "PriceUSD"),
        "supply_vs_coinmetrics": compare(kote_supply, coin, "value", "SplyCur"),
        "thermocap_vs_coinmetrics": compare(kote_thermocap, coin, "value", "RevAllTimeUSD"),
    }

    # Export derived daily candidates for independent offline review.
    out_csv = OUT / "kotecharts_research10_candidates.csv"
    columns = ["date_utc", "fees_btc", "cdd_btc_days", "price_usd", "supply_btc",
               "miner_revenue_usd", "thermocap_usd", "price_to_terminal_price", "mctc_ratio"]
    with out_csv.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for day in all_days:
            writer.writerow({"date_utc": day, **candidate[day]})

    summary = {
        "status": "validation_only",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": "Kote Charts",
        "attribution": "Data: Kote Charts — https://kotecharts.com",
        "licence": "Non-commercial research use only; attribution required",
        "charts": meta,
        "candidate_rows": len(candidate),
        "candidate_first_date": all_days[0] if all_days else None,
        "candidate_last_date": all_days[-1] if all_days else None,
        "comparisons": comparisons,
        "notes": [
            "No Production or Research10 application files were modified.",
            "No risk scores were calculated and no provider was promoted.",
            "Terminal price and MCTC are exploratory reconstructions; compare formulas and history before use.",
            "Any missing date invalidates subsequent cumulative terminal-price and thermocap values; history is never restarted mid-series.",
        ],
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, allow_nan=False)+"\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, allow_nan=False))
    if any(meta[k]["rows"] < 365 for k in CHART_FIELDS):
        raise SystemExit("Insufficient history: one or more Kote chart series has fewer than 365 rows")


if __name__ == "__main__":
    main()
