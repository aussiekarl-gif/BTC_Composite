#!/usr/bin/env python3
"""Research-only diagnostics for selected matched-date outliers. Raw values are not logged."""
import csv
import json
import math
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE = "https://bitview.space"
ROOT = "data/research/cowen_onchain"
AETH_PATH = f"{ROOT}/bitcoin_network_daily_aethereal.csv"
CM_PATH = f"{ROOT}/coinmetrics_btc_daily_community.csv"

SELECTED = {
    "fees_aeth": ("fees_btc", "aeth_fees", [
        "2012-02-15", "2012-03-26", "2011-01-28", "2013-10-11",
        "2025-07-25", "2024-12-02", "2025-01-28",
    ]),
    "fees_cm": ("fees_btc", "cm_fees", [
        "2011-02-21", "2011-01-27", "2012-08-10", "2012-02-15", "2012-03-26",
        "2014-09-07",
    ]),
    "revenue_aeth": ("coinbase_usd", "aeth_revenue", [
        "2010-09-16", "2012-10-07", "2013-12-16", "2012-10-26", "2012-10-27",
    ]),
    "revenue_cm": ("coinbase_usd", "cm_revenue", [
        "2013-04-11", "2020-03-12", "2011-06-11", "2010-11-08", "2010-11-06",
    ]),
    "hashrate_aeth": ("hashrate_ths", "aeth_hash", [
        "2010-07-16", "2010-06-23", "2010-06-20", "2010-04-01", "2010-04-05",
    ]),
}


def get_json(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "BTC_Composite-research/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_daily(series):
    path = f"/api/series/{urllib.parse.quote(series, safe='')}/day1"
    length = get_json(path + "/len")
    if not isinstance(length, int) or length <= 0:
        raise ValueError(f"Invalid length for {series}/day1")
    obj = get_json(path + f"?start=0&end={length}")
    if not isinstance(obj, dict) or not isinstance(obj.get("data"), list) or len(obj["data"]) != length:
        raise ValueError(f"Unexpected daily range response for {series}")
    return obj["data"]


def read_rows(path):
    rows = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            day = row.get("date_utc", "")[:10]
            if day:
                rows[day] = row
    return rows


def num(value):
    if value in (None, "", "nan", "NaN", "null"):
        return None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def day_at(i):
    return (date(2009, 1, 1) + timedelta(days=i)).isoformat()


def ratio_metrics(candidate, reference):
    if candidate is None or reference is None or abs(reference) < 1e-12:
        return None
    ratio = candidate / reference
    return {
        "candidate_reference_ratio": ratio,
        "absolute_error": abs(candidate-reference),
        "absolute_percentage_error": abs(ratio-1)*100,
    }


def main():
    health = get_json("/health")
    if health.get("status") != "healthy" or int(health.get("blocks_behind", -1)) != 0:
        raise SystemExit("Bitview health not current; diagnostics fail closed")
    series = {
        "fees_btc": fetch_daily("fees_sum_24h"),
        "fees_usd": fetch_daily("fees_sum_24h_usd"),
        "coinbase_usd": fetch_daily("coinbase_sum_24h_usd"),
        "hashrate": fetch_daily("hashrate"),
    }
    maps = {name: {day_at(i): num(v) for i,v in enumerate(values)} for name,values in series.items()}
    aeth, cm = read_rows(AETH_PATH), read_rows(CM_PATH)
    aeth_fees = {d:num(r.get("fees_btc")) for d,r in aeth.items()}
    aeth_revenue = {d:num(r.get("miners_revenue_usd")) for d,r in aeth.items()}
    aeth_hash = {d:num(r.get("hashrate_ths")) for d,r in aeth.items()}
    cm_fees = {d:num(r.get("FeeTotNtv")) for d,r in cm.items()}
    cm_fee_usd = {d:(num(r.get("FeeTotNtv"))*num(r.get("PriceUSD")) if num(r.get("FeeTotNtv")) is not None and num(r.get("PriceUSD")) is not None else None) for d,r in cm.items()}
    cm_revenue = {}
    for d,r in cm.items():
        iss, fees, price = num(r.get("IssTotUSD")), num(r.get("FeeTotNtv")), num(r.get("PriceUSD"))
        if iss is not None and fees is not None and price is not None:
            cm_revenue[d] = iss + fees*price
    aeth_fee_usd = {d:(aeth_fees[d]*num(aeth[d].get("price_usd")) if aeth_fees.get(d) is not None and num(aeth[d].get("price_usd")) is not None else None) for d in aeth}
    bitview_hash_ths = {d:(v/1e12 if v is not None else None) for d,v in maps["hashrate"].items()}

    definitions = (
        ("fees_aeth", maps["fees_btc"], aeth_fees, "BTC/day", "Aethereal fees"),
        ("fees_cm", maps["fees_btc"], cm_fees, "BTC/day", "Coin Metrics native fees"),
        ("fees_usd_aeth", maps["fees_usd"], aeth_fee_usd, "USD/day", "Aethereal fees × daily price (approx)"),
        ("fees_usd_cm", maps["fees_usd"], cm_fee_usd, "USD/day", "Coin Metrics fees × PriceUSD"),
        ("revenue_aeth", maps["coinbase_usd"], aeth_revenue, "USD/day", "Aethereal miner revenue"),
        ("revenue_cm", maps["coinbase_usd"], cm_revenue, "USD/day", "Coin Metrics-derived total revenue"),
        ("hashrate_aeth", bitview_hash_ths, aeth_hash, "TH/s", "Aethereal hashrate"),
    )
    diagnostics = []
    for key, candidate, reference, unit, ref_name in definitions:
        selected_dates = SELECTED.get(key, (None, None, []))[2]
        for day in selected_dates:
            c, r = candidate.get(day), reference.get(day)
            stats = ratio_metrics(c, r)
            if stats is None:
                diagnostics.append({"metric": key, "date": day, "reference": ref_name, "status": "missing/zero reference"})
                continue
            diagnostics.append({
                "metric": key, "date": day, "reference": ref_name, "unit": unit,
                **stats,
            })
    print(json.dumps({
        "attribution": "Bitview (bitview.space), CC BY 4.0",
        "purpose": "Selected discrepancy diagnostics; no raw series values are logged.",
        "health": {"status": health.get("status"), "blocks_behind": health.get("blocks_behind"), "tip_height": health.get("tip_height")},
        "diagnostics": diagnostics,
        "raw_values_withheld": True,
    }, indent=2, sort_keys=True))
    if not diagnostics:
        raise SystemExit("No diagnostics produced")

if __name__ == "__main__":
    main()
