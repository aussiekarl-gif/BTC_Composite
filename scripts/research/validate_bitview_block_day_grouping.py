#!/usr/bin/env python3
"""Research-only validation of Bitview block-day grouping against Aethereal transactions/tx_per_block."""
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
    values = []
    for start in range(0, length, CHUNK):
        end = min(length, start + CHUNK)
        path = f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}?start={start}&end={end}"
        obj = get_json(path)
        if not isinstance(obj, dict) or not isinstance(obj.get("data"), list) or len(obj["data"]) != end-start:
            raise ValueError(f"Invalid range data for {series}/{index}")
        values.extend(obj["data"])
        time.sleep(0.15)
    return values


def read_aeth():
    rows = {}
    with open(AETH_PATH, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            day = row.get("date_utc", "")[:10]
            if day:
                rows[day] = row
    return rows


def num(v):
    if v in (None, "", "nan", "NaN", "null"):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def day_for_index(i):
    return (date(2009, 1, 1) + timedelta(days=i)).isoformat()


def corr(x, y):
    if len(x) < 2:
        return None
    mx, my = statistics.mean(x), statistics.mean(y)
    sx, sy = statistics.pstdev(x), statistics.pstdev(y)
    if not sx or not sy:
        return None
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/(len(x)*sx*sy)


def summary(candidate, reference):
    pairs = [(candidate[d], reference[d], d) for d in sorted(candidate.keys() & reference.keys()) if candidate[d] is not None and reference[d] is not None]
    if not pairs:
        return {"n": 0}
    x, y = [p[0] for p in pairs], [p[1] for p in pairs]
    nonzero = [(a,b,d) for a,b,d in pairs if abs(b)>1e-12]
    ape = [abs(a-b)/abs(b)*100 for a,b,d in nonzero]
    worst = sorted(((abs(a-b)/abs(b)*100,d) for a,b,d in nonzero), reverse=True)[:10]
    return {
        "n": len(pairs), "first_date": pairs[0][2], "last_date": pairs[-1][2],
        "correlation": corr(x,y),
        "median_ape_pct": statistics.median(ape) if ape else None,
        "mean_ape_pct": statistics.mean(ape) if ape else None,
        "mean_bias_candidate_minus_reference": statistics.mean(a-b for a,b,d in pairs),
        "mae": statistics.mean(abs(a-b) for a,b,d in pairs),
        "zero_reference_excluded": len(pairs)-len(nonzero),
        "worst_dates": [{"date":d,"ape_pct":e} for e,d in worst],
    }


def main():
    health = get_json("/health")
    if health.get("status") != "healthy" or int(health.get("blocks_behind", -1)) != 0:
        raise SystemExit("Bitview health is not current")
    tip = int(health.get("tip_height", -1))
    height_len = get_json("/api/series/block_day1/height/len")
    if not isinstance(height_len, int) or height_len != tip+1:
        raise SystemExit("Block-day series length/tip mismatch")
    block_day_values = fetch_all("block_day1", "height", height_len)
    blocks = {}
    for value in block_day_values:
        idx = num(value)
        if idx is not None and idx >= 0:
            day = day_for_index(int(idx))
            blocks[day] = blocks.get(day, 0) + 1

    aeth = read_aeth()
    aeth_blocks = {}
    for day, row in aeth.items():
        tx, tx_per_block = num(row.get("transactions")), num(row.get("tx_per_block"))
        if tx is not None and tx_per_block is not None and tx_per_block > 0:
            aeth_blocks[day] = tx / tx_per_block

    daily_len = get_json("/api/series/coinbase_sum_24h_usd/day1/len")
    if not isinstance(daily_len, int) or daily_len < 5000:
        raise SystemExit("Daily series coverage unexpectedly short")
    for i in range(daily_len):
        blocks.setdefault(day_for_index(i), 0)
    overall = summary(blocks, aeth_blocks)

    period_stats = []
    for start, end in PERIODS:
        candidate = {d:v for d,v in blocks.items() if start <= d <= end}
        reference = {d:v for d,v in aeth_blocks.items() if start <= d <= end}
        pairs = [(candidate[d], reference[d]) for d in candidate.keys() & reference.keys() if candidate[d] is not None and reference[d] is not None]
        if pairs:
            x, y = zip(*pairs)
            nonzero = [(a,b) for a,b in pairs if abs(b)>1e-12]
            ape = [abs(a-b)/abs(b)*100 for a,b in nonzero]
            period_stats.append({
                "period": f"{start[:4]}-{end[:4]}", "n": len(pairs),
                "bitview_blocks_mean": statistics.mean(x), "bitview_blocks_median": statistics.median(x),
                "aeth_est_blocks_mean": statistics.mean(y), "aeth_est_blocks_median": statistics.median(y),
                "correlation": corr(list(x), list(y)),
                "median_ape_pct": statistics.median(ape) if ape else None,
                "mean_ape_pct": statistics.mean(ape) if ape else None,
                "bias": statistics.mean(a-b for a,b in pairs),
            })
    high = [(d,v) for d,v in blocks.items() if v > 300]
    low = [(d,v) for d,v in blocks.items() if v < 50]
    report = {
        "attribution": "Bitview (bitview.space), CC BY 4.0",
        "purpose": "Validate block-day grouping using independent daily transactions/average transactions per block cross-check.",
        "health": {"status": health.get("status"), "blocks_behind": health.get("blocks_behind"), "tip_height": tip},
        "coverage": {"height_length": height_len, "daily_length": daily_len, "daily_start": "2009-01-01", "daily_end": day_for_index(daily_len-1)},
        "overall": overall,
        "periods": period_stats,
        "block_count_extremes": {
            "days_over_300_blocks": len(high),
            "days_under_50_blocks": len(low),
            "highest_days": [{"date":d,"blocks":v} for d,v in sorted(high,key=lambda x:x[1],reverse=True)[:10]],
            "lowest_days": [{"date":d,"blocks":v} for d,v in sorted(low,key=lambda x:x[1])[:10]],
        },
        "method_notes": [
            "Aethereal estimated blocks/day is transactions / tx_per_block; tx_per_block is an average and may be rounded.",
            "Bitview blocks/day is the count of heights grouped by block_day1 UTC date.",
            "No raw source arrays are logged or stored; only aggregate diagnostics and extreme block-count dates are printed.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    if overall.get("n", 0) < 5000 or len(period_stats) != 5:
        raise SystemExit("Insufficient matched block-day validation coverage")


if __name__ == "__main__":
    main()
