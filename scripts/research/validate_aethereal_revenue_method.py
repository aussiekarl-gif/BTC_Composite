#!/usr/bin/env python3
"""Research-only test of Aethereal miner-revenue definition against actual Bitview daily blocks."""
import csv
import json
import math
import statistics
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE = "https://bitview.space"
AETH_PATH = "data/research/cowen_onchain/bitcoin_network_daily_aethereal.csv"
CHUNK = 10_000
PERIODS = (
    ("2009-01-01", "2012-12-31"),
    ("2013-01-01", "2016-12-31"),
    ("2017-01-01", "2020-12-31"),
    ("2021-01-01", "2023-12-31"),
    ("2024-01-01", "2026-11-29"),
)


def get_json(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "BTC_Composite-research/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_all(series, index, length):
    out = []
    for start in range(0, length, CHUNK):
        end = min(length, start + CHUNK)
        path = f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}?start={start}&end={end}"
        obj = get_json(path)
        if not isinstance(obj, dict) or not isinstance(obj.get("data"), list) or len(obj["data"]) != end-start:
            raise ValueError(f"Range response invalid for {series}/{index}")
        out.extend(obj["data"])
        time.sleep(0.15)
    return out


def read_aeth():
    rows = {}
    with open(AETH_PATH, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            d = row.get("date_utc", "")[:10]
            if d:
                rows[d] = row
    return rows


def num(value):
    if value in (None, "", "nan", "NaN", "null"):
        return None
    try:
        v = float(value)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def reward(day):
    if day >= "2024-04-20":
        return 3.125
    if day >= "2020-05-11":
        return 6.25
    if day >= "2016-07-09":
        return 12.5
    if day >= "2012-11-28":
        return 25.0
    if day >= "2009-01-01":
        return 50.0
    return 0.0


def day_for_index(i):
    return (date(2009,1,1)+timedelta(days=i)).isoformat()


def corr(x,y):
    if len(x)<2:
        return None
    mx,my=statistics.mean(x),statistics.mean(y)
    sx,sy=statistics.pstdev(x),statistics.pstdev(y)
    if not sx or not sy:
        return None
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/(len(x)*sx*sy)


def error_summary(label,candidate,reference):
    pairs=[(candidate[d],reference[d]) for d in sorted(candidate.keys()&reference.keys()) if candidate[d] is not None and reference[d] is not None]
    if not pairs:
        return {"label":label,"n":0}
    x,y=zip(*pairs)
    nz=[(a,b) for a,b in pairs if abs(b)>1e-12]
    ape=[abs(a-b)/abs(b)*100 for a,b in nz]
    return {
        "label":label,"n":len(pairs),
        "median_ape_pct":statistics.median(ape) if ape else None,
        "mean_ape_pct":statistics.mean(ape) if ape else None,
        "correlation":corr(list(x),list(y)),
        "mean_bias_candidate_minus_reference":statistics.mean(a-b for a,b in pairs),
        "mae":statistics.mean(abs(a-b) for a,b in pairs),
        "zero_reference_excluded":len(pairs)-len(nz),
    }


def main():
    health=get_json("/health")
    if health.get("status")!="healthy" or int(health.get("blocks_behind",-1))!=0:
        raise SystemExit("Bitview unhealthy/behind; validation fails closed")
    aeth=read_aeth()
    day_len=get_json("/api/series/block_day1/height/len")
    if not isinstance(day_len,int) or day_len<=0:
        raise SystemExit("Invalid block_day1 height length")
    block_day_values=fetch_all("block_day1","height",day_len)
    blocks_by_day={}
    for v in block_day_values:
        dv=num(v)
        if dv is not None and dv>=0:
            d=day_for_index(int(dv))
            blocks_by_day[d]=blocks_by_day.get(d,0)+1
    daily_len=get_json("/api/series/coinbase_sum_24h_usd/day1/len")
    bitview_coinbase_usd_values=fetch_all("coinbase_sum_24h_usd","day1",daily_len)
    bitview_coinbase_usd={day_for_index(i):num(v) for i,v in enumerate(bitview_coinbase_usd_values)}

    aeth_revenue={d:num(r.get("miners_revenue_usd")) for d,r in aeth.items()}
    aeth_price={d:num(r.get("price_usd")) for d,r in aeth.items()}
    aeth_fees={d:num(r.get("fees_btc")) for d,r in aeth.items()}
    aeth_formula_144={}
    actual_block_formula={}
    block_ratio={}
    for d,r in aeth.items():
        price,fees=aeth_price.get(d),aeth_fees.get(d)
        if price is None or fees is None:
            continue
        subsidy=reward(d)
        aeth_formula_144[d]=144*subsidy*price+fees*price
        nblocks=blocks_by_day.get(d,0)
        actual_block_formula[d]=nblocks*subsidy*price+fees*price
        block_ratio[d]=nblocks/144

    revenue_ratio={}
    common=sorted(bitview_coinbase_usd.keys()&aeth_revenue.keys())
    for d in common:
        b,a=bitview_coinbase_usd.get(d),aeth_revenue.get(d)
        if b is not None and a is not None and abs(a)>1e-12:
            revenue_ratio[d]=b/a

    comparisons=[
        error_summary("Aethereal revenue field vs 144-block subsidy + fees formula",aeth_revenue,aeth_formula_144),
        error_summary("Bitview actual coinbase USD vs Aethereal revenue",bitview_coinbase_usd,aeth_revenue),
        error_summary("Bitview coinbase USD vs actual daily block count + subsidy + Aeth fees/price",bitview_coinbase_usd,actual_block_formula),\n        error_summary("Aethereal revenue vs actual daily blocks + subsidy + fees formula",aeth_revenue,actual_block_formula),
    ]
    formula_error=[]
    for d in sorted(aeth_revenue.keys()&aeth_formula_144.keys()):
        if aeth_revenue[d] is not None and aeth_formula_144[d] is not None and aeth_formula_144[d]>0:
            formula_error.append(aeth_revenue[d]/aeth_formula_144[d])
    block_ratio_values=[]
    revenue_ratio_values=[]
    for d in sorted(block_ratio.keys()&revenue_ratio.keys()):
        block_ratio_values.append(block_ratio[d])
        revenue_ratio_values.append(revenue_ratio[d])

    era_stats=[]
    for start,end in PERIODS:
        days=[d for d in blocks_by_day if start<=d<=end]
        counts=[blocks_by_day[d] for d in days]
        common_a=[d for d in aeth_revenue if start<=d<=end and d in aeth_formula_144]
        common_b=[d for d in revenue_ratio if start<=d<=end]
        if counts:
            era_stats.append({
                "period":f"{start[:4]}-{end[:4]}",
                "days_with_blocks":len(counts),
                "mean_blocks_per_day":statistics.mean(counts),
                "median_blocks_per_day":statistics.median(counts),
                "min_blocks_per_day":min(counts),
                "max_blocks_per_day":max(counts),
                "aeth_revenue_formula_median_ratio":statistics.median([aeth_revenue[d]/aeth_formula_144[d] for d in common_a if aeth_formula_144[d]>0 and aeth_revenue[d] is not None]),\n                "aeth_revenue_actual_blocks_median_ratio":statistics.median([aeth_revenue[d]/actual_block_formula[d] for d in common_a if actual_block_formula.get(d) is not None and actual_block_formula[d]>0 and aeth_revenue[d] is not None]),\n                "aeth_revenue_actual_blocks_median_ape_pct":statistics.median([abs(aeth_revenue[d]/actual_block_formula[d]-1)*100 for d in common_a if actual_block_formula.get(d) is not None and actual_block_formula[d]>0 and aeth_revenue[d] is not None]),
                "bitview_vs_aeth_revenue_median_ratio":statistics.median([revenue_ratio[d] for d in common_b]),
                "median_actual_blocks_over_144":statistics.median([blocks_by_day[d]/144 for d in days]),
            })
    report={
        "attribution":"Bitview (bitview.space), CC BY 4.0",
        "purpose":"Research-only methodology check; no source integration.",
        "health":{"status":health.get("status"),"blocks_behind":health.get("blocks_behind"),"tip_height":health.get("tip_height")},
        "block_series_length":day_len,
        "daily_series_length":daily_len,
        "daily_coverage":{"first":"2009-01-01","last":day_for_index(daily_len-1)},
        "comparisons":comparisons,
        "aeth_revenue_vs_144_formula_ratio":{"n":len(formula_error),"median":statistics.median(formula_error) if formula_error else None,"mean":statistics.mean(formula_error) if formula_error else None},
        "corr_actual_blocks_over_144_vs_bitview_aeth_revenue_ratio":corr(block_ratio_values,revenue_ratio_values),\n        "corr_actual_blocks_over_144_vs_aeth_revenue_over_144_formula":corr([block_ratio[d] for d in sorted(block_ratio.keys()&aeth_revenue.keys()&aeth_formula_144.keys()) if aeth_formula_144[d]>0 and aeth_revenue[d] is not None],[aeth_revenue[d]/aeth_formula_144[d] for d in sorted(block_ratio.keys()&aeth_revenue.keys()&aeth_formula_144.keys()) if aeth_formula_144[d]>0 and aeth_revenue[d] is not None]),
        "era_stats":era_stats,
        "method_notes":[
            "Aethereal revenue formula is tested using its own daily price and fees against 144 blocks/day × subsidy + fees.",
            "Bitview coinbase USD represents actual coinbase outputs valued at block spot prices; the daily series is a trailing 24-hour window.",
            "Actual-block-count formula uses Bitview blocks/day but Aethereal daily price and fees, so it is a diagnostic with known daily price/window differences.",
            "No raw daily values are printed or saved; only aggregate formula/error and block-count statistics.",
        ],
    }
    print(json.dumps(report,indent=2,sort_keys=True))
    if len(comparisons)!=3 or day_len<500000 or daily_len<5000:
        raise SystemExit("Validation coverage insufficient")

if __name__=="__main__":
    main()
