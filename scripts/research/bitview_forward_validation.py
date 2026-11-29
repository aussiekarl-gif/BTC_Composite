#!/usr/bin/env python3
"""Weekly research-only forward validation of Bitview vs repository source snapshots."""
import csv
import json
import math
import statistics
import time
import urllib.parse
import urllib.request
from datetime import date, timedelta

BASE="https://bitview.space"
AETH_PATH="data/research/cowen_onchain/bitcoin_network_daily_aethereal.csv"
CM_PATH="data/research/cowen_onchain/coinmetrics_btc_daily_community.csv"
WINDOWS=(7,30)


def get_json(path):
    req=urllib.request.Request(BASE+path,headers={"User-Agent":"BTC_Composite-research/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))


def fetch_range(series,index,start,end):
    path=f"/api/series/{urllib.parse.quote(series,safe='')}/{urllib.parse.quote(index,safe='')}?start={start}&end={end}"
    obj=get_json(path)
    if not isinstance(obj,dict) or not isinstance(obj.get("data"),list) or len(obj["data"])!=end-start:
        raise ValueError(f"Invalid series range {series}/{index}")
    return obj["data"]


def read_rows(path):
    rows={}
    with open(path,encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            d=row.get("date_utc","")[:10]
            if d:
                rows[d]=row
    return rows


def num(v):
    if v in (None,"","nan","NaN","null"):
        return None
    try:
        x=float(v)
    except (TypeError,ValueError):
        return None
    return x if math.isfinite(x) else None


def day_for_index(i):
    return (date(2009,1,1)+timedelta(days=i)).isoformat()


def compare(label,candidate,reference,start,end):
    pairs=[(candidate[d],reference[d],d) for d in sorted(candidate.keys()&reference.keys()) if start<=d<=end and candidate[d] is not None and reference[d] is not None]
    if not pairs:
        return {"metric":label,"n":0,"window_start":start,"window_end":end}
    x,y=[p[0] for p in pairs],[p[1] for p in pairs]
    nonzero=[(a,b,d) for a,b,d in pairs if abs(b)>1e-12]
    ape=[abs(a-b)/abs(b)*100 for a,b,d in nonzero]
    mx,my=statistics.mean(x),statistics.mean(y)
    sx,sy=statistics.pstdev(x),statistics.pstdev(y)
    corr=None if not sx or not sy else sum((a-mx)*(b-my) for a,b in zip(x,y))/(len(x)*sx*sy)
    return {
        "metric":label,"n":len(pairs),"window_start":start,"window_end":end,
        "first_date":pairs[0][2],"last_date":pairs[-1][2],"correlation":corr,
        "median_ape_pct":statistics.median(ape) if ape else None,
        "mean_ape_pct":statistics.mean(ape) if ape else None,
        "mean_bias_candidate_minus_reference":statistics.mean(a-b for a,b,d in pairs),
        "zero_reference_excluded":len(pairs)-len(nonzero),
    }


def main():
    health=get_json("/health")
    if health.get("status")!="healthy" or int(health.get("blocks_behind",-1))!=0:
        raise SystemExit("Bitview health is not current")
    tip=int(health.get("tip_height",-1))
    daily_len=get_json("/api/series/fees_sum_24h/day1/len")
    if not isinstance(daily_len,int) or daily_len<5000:
        raise SystemExit("Bitview daily-series coverage too short")
    latest_day=day_for_index(daily_len-1)
    daily_start=max(0,daily_len-30)
    daily_series={
        "fees_btc":fetch_range("fees_sum_24h","day1",daily_start,daily_len),
        "fees_usd":fetch_range("fees_sum_24h_usd","day1",daily_start,daily_len),
        "coinbase_btc":fetch_range("coinbase_sum_24h","day1",daily_start,daily_len),
        "coinbase_usd":fetch_range("coinbase_sum_24h_usd","day1",daily_start,daily_len),
        "hashrate_hs":fetch_range("hashrate","day1",daily_start,daily_len),
    }
    daymaps={name:{day_for_index(daily_start+i):num(v) for i,v in enumerate(values)} for name,values in daily_series.items()}

    # Aggregate recent block-level transactions by UTC day; 6,000 heights covers ~40 days.
    height_len=get_json("/api/series/tx_count/height/len")
    if not isinstance(height_len,int) or height_len!=tip+1:
        raise SystemExit("Block-height series length/tip mismatch")
    block_start=max(0,height_len-6000)
    tx_values=fetch_range("tx_count","height",block_start,height_len)
    block_day_values=fetch_range("block_day1","height",block_start,height_len)
    tx_daily={}
    for day_idx,tx in zip(block_day_values,tx_values):
        day_idx,tx=num(day_idx),num(tx)
        if day_idx is not None and tx is not None and day_idx>=0 and tx>=0:
            d=day_for_index(int(day_idx))
            tx_daily[d]=tx_daily.get(d,0)+int(tx)

    aeth,cm=read_rows(AETH_PATH),read_rows(CM_PATH)
    aeth_latest=max(aeth) if aeth else None
    cm_latest=max(cm) if cm else None
    if not aeth_latest or not cm_latest:
        raise SystemExit("Reference snapshot date missing")
    aeth_age=(date.fromisoformat(latest_day)-date.fromisoformat(aeth_latest)).days
    cm_age=(date.fromisoformat(latest_day)-date.fromisoformat(cm_latest)).days
    if aeth_age>3 or cm_age>3:
        raise SystemExit(f"Reference snapshots stale vs Bitview: Aeth age={aeth_age}d, CM age={cm_age}d")

    aeth_fees={d:num(r.get("fees_btc")) for d,r in aeth.items()}
    aeth_tx={d:num(r.get("transactions")) for d,r in aeth.items()}
    aeth_hash={d:num(r.get("hashrate_ths")) for d,r in aeth.items()}
    aeth_revenue={d:num(r.get("miners_revenue_usd")) for d,r in aeth.items()}
    cm_fees={d:num(r.get("FeeTotNtv")) for d,r in cm.items()}
    cm_revenue,cm_revenue_btc={},{}
    for d,r in cm.items():
        issuance,fees,price=num(r.get("IssTotUSD")),num(r.get("FeeTotNtv")),num(r.get("PriceUSD"))
        if issuance is not None and fees is not None and price is not None:
            cm_revenue[d]=issuance+fees*price
            if price>0:
                cm_revenue_btc[d]=issuance/price+fees

    bitview_hash_ths={d:v/1e12 if v is not None else None for d,v in daymaps["hashrate_hs"].items()}
    metrics=[
        ("transactions/day vs Aethereal",tx_daily,aeth_tx,0.5),
        ("fees BTC vs Aethereal",daymaps["fees_btc"],aeth_fees,5.0),
        ("fees BTC vs Coin Metrics",daymaps["fees_btc"],cm_fees,5.0),
        ("hashrate TH/s vs Aethereal",bitview_hash_ths,aeth_hash,5.0),
        ("coinbase USD vs Aethereal revenue",daymaps["coinbase_usd"],aeth_revenue,10.0),
        ("coinbase USD vs CM-derived revenue",daymaps["coinbase_usd"],cm_revenue,10.0),
        ("coinbase BTC vs CM-derived revenue BTC",daymaps["coinbase_btc"],cm_revenue_btc,5.0),
    ]
    results=[]
    checks=[]
    for window in WINDOWS:
        start=day_for_index(max(0,daily_len-window))
        end=latest_day
        for label,candidate,reference,threshold in metrics:
            r=compare(label,candidate,reference,start,end)
            r["threshold_median_ape_pct"]=threshold
            r["pass_threshold"]=r.get("median_ape_pct") is not None and r["median_ape_pct"]<=threshold
            results.append(r)
            if window==30:
                if r.get("n",0)<20 or not r["pass_threshold"]:
                    checks.append(f"30-day threshold/coverage failed: {label} n={r.get('n')} medianAPE={r.get('median_ape_pct')}")
            elif r.get("n",0)<3:
                checks.append(f"7-day matched coverage too low: {label} n={r.get('n')}")
    report={
        "attribution":"Bitview (bitview.space), CC BY 4.0",
        "purpose":"Weekly forward validation; aggregate metrics only; no notifications or source substitution.",
        "capture_utc_date":date.today().isoformat(),
        "bitview":{"health":health.get("status"),"blocks_behind":health.get("blocks_behind"),"tip_height":tip,"daily_series_length":daily_len,"latest_daily_date":latest_day},
        "references":{"aethereal_latest":aeth_latest,"aethereal_age_days":aeth_age,"coinmetrics_latest":cm_latest,"coinmetrics_age_days":cm_age},
        "results":results,
        "threshold_failures":checks,
        "raw_values_withheld":True,
    }
    print(json.dumps(report,indent=2,sort_keys=True))
    if checks:
        raise SystemExit("Forward-validation threshold/coverage check failed")

if __name__=="__main__":
    main()
