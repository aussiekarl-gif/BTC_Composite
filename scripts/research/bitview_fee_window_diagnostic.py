#!/usr/bin/env python3
"""Research-only test of rolling 24h Bitview fee series vs UTC-day block-fee sums."""
import csv
import json
import math
import statistics
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

BASE = "https://bitview.space"
AETH_PATH = "data/research/cowen_onchain/bitcoin_network_daily_aethereal.csv"
CM_PATH = "data/research/cowen_onchain/coinmetrics_btc_daily_community.csv"
CHUNK = 10_000
PERIODS = (
    ("2009-01-01", "2012-12-31"),
    ("2013-01-01", "2016-12-31"),
    ("2017-01-01", "2020-12-31"),
    ("2021-01-01", "2023-12-31"),
    ("2024-01-01", "2026-11-29"),
)


def get_json(path):
    req = urllib.request.Request(BASE + path, headers={"User-Agent": "BTC_Composite-research/1.0", "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_all(series, index, length):
    values = []
    for start in range(0, length, CHUNK):
        end = min(length, start + CHUNK)
        path = f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}?start={start}&end={end}"
        obj = get_json(path)
        if not isinstance(obj, dict) or not isinstance(obj.get("data"), list) or len(obj["data"]) != end-start:
            raise ValueError(f"Range response invalid for {series}/{index}")
        values.extend(obj["data"])
        time.sleep(0.15)
    return values


def read_rows(path):
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            day = row.get("date_utc", "")[:10]
            if day:
                out[day] = row
    return out


def num(v):
    if v in (None, "", "nan", "NaN", "null"):
        return None
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def day_for_ts(ts):
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).date().isoformat()


def daily_index(i):
    return (date(2009, 1, 1) + timedelta(days=int(i))).isoformat()


def metrics(label, candidate, reference, start=None, end=None):
    common = sorted(candidate.keys() & reference.keys())
    pairs = [(candidate[d], reference[d]) for d in common if candidate[d] is not None and reference[d] is not None and (start is None or d >= start) and (end is None or d <= end)]
    if not pairs:
        return {"label": label, "n": 0}
    nz = [(x,y) for x,y in pairs if abs(y) > 1e-12]
    ape = [abs(x-y)/abs(y)*100 for x,y in nz]
    return {
        "label": label, "n": len(pairs), "zero_reference_excluded": len(pairs)-len(nz),
        "median_ape_pct": statistics.median(ape) if ape else None,
        "mean_ape_pct": statistics.mean(ape) if ape else None,
        "correlation": corr([x for x,y in pairs], [y for x,y in pairs]),
        "mean_bias_candidate_minus_reference": statistics.mean(x-y for x,y in pairs),
    }


def corr(x, y):
    if len(x) < 2:
        return None
    mx,my=statistics.mean(x),statistics.mean(y)
    sx,sy=statistics.pstdev(x),statistics.pstdev(y)
    if sx == 0 or sy == 0:
        return None
    return sum((a-mx)*(b-my) for a,b in zip(x,y))/(len(x)*sx*sy)


def main():
    health=get_json("/health")
    if health.get("status") != "healthy" or int(health.get("blocks_behind",-1)) != 0:
        raise SystemExit("Bitview unhealthy/behind; diagnostic fails closed")
    tip=int(health.get("tip_height",-1))
    fee_len=get_json("/api/series/fees/height/len")
    ts_len=get_json("/api/series/timestamp/height/len")
    if not isinstance(fee_len,int) or fee_len <= 0 or fee_len != ts_len or fee_len != tip+1:
        raise SystemExit(f"Block series length mismatch fees={fee_len}, timestamps={ts_len}, tip={tip}")
    fee_blocks=fetch_all("fees","height",fee_len)
    timestamps=fetch_all("timestamp","height",ts_len)
    utc_sums={}
    for ts,fee in zip(timestamps,fee_blocks):
        t,f=num(ts),num(fee)
        if t is None or f is None or f < 0:
            continue
        d=day_for_ts(t)
        utc_sums[d]=utc_sums.get(d,0.0)+f

    daily_len=get_json("/api/series/fees_sum_24h/day1/len")
    rolling={daily_index(i):num(v) for i,v in enumerate(fetch_all("fees_sum_24h","day1",daily_len))}
    aeth=read_rows(AETH_PATH)
    cm=read_rows(CM_PATH)
    aeth_ref={d:num(r.get("fees_btc")) for d,r in aeth.items()}
    cm_ref={d:num(r.get("FeeTotNtv")) for d,r in cm.items()}

    comparisons=[]
    for ref_name, ref in (("Aethereal daily fees BTC",aeth_ref),("Coin Metrics FeeTotNtv",cm_ref)):
        comparisons.append(metrics(f"Bitview trailing-24h fees vs {ref_name}",rolling,ref))
        comparisons.append(metrics(f"Bitview UTC-day sum of per-block fees vs {ref_name}",utc_sums,ref))
    eras=[]
    for start,end in PERIODS:
        for ref_name,ref in (("Aethereal",aeth_ref),("Coin Metrics",cm_ref)):
            eras.append({
                "era": f"{start[:4]}-{end[:4]}",
                "reference": ref_name,
                "rolling_24h": metrics("rolling",rolling,ref,start,end),
                "utc_block_sum": metrics("utc_block_sum",utc_sums,ref,start,end),
            })
    # Compare the two Bitview definitions directly; no raw series values or exact outlier values are printed.
    internal=metrics("Bitview UTC-day block-fee sum vs rolling-24h series",utc_sums,rolling)
    report={
        "purpose":"Exploratory research: test whether UTC-day per-block fee aggregation better matches UTC-day references than Bitview's trailing-24h daily series.",
        "attribution":"Bitview (bitview.space), CC BY 4.0",
        "capture_date_utc":date.today().isoformat(),
        "health":{"status":health.get("status"),"blocks_behind":health.get("blocks_behind"),"tip_height":tip},
        "coverage":{"fee_blocks":fee_len,"fee_series_days":daily_len,"utc_day_count":len(utc_sums),"first_day":min(utc_sums) if utc_sums else None,"last_day":max(utc_sums) if utc_sums else None},
        "comparisons":comparisons,"era_comparisons":eras,"bitview_internal_comparison":internal,
        "notes":["Per-block fees are aggregated by block timestamp UTC calendar day; no raw values or downloadable artifacts are produced.",
        "UTC-day block aggregation is a diagnostic candidate, not a source acceptance or substitution decision.",
        "Missing values are excluded, zero-reference values excluded from percentage-error metrics and counted.",
        "The test does not establish the cause of historical outliers; it only tests whether aggregation-window choice changes parity."],
    }
    print(json.dumps(report,indent=2,sort_keys=True))
    if fee_len < 100000 or len(utc_sums) < 1000 or any(c.get("n",0) < 1000 for c in comparisons):
        raise SystemExit("Insufficient matched coverage for fee-window diagnostic")


if __name__ == "__main__":
    main()
