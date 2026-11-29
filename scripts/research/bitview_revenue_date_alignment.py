#!/usr/bin/env python3
"""Research-only Bitview coinbase USD daily alignment test against Aethereal and CM-derived revenue."""
import csv, json, math, statistics, time, urllib.parse, urllib.request
from datetime import date, timedelta

BASE = "https://bitview.space"
AETH_PATH = "data/research/cowen_onchain/bitcoin_network_daily_aethereal.csv"
CM_PATH = "data/research/cowen_onchain/coinmetrics_btc_daily_community.csv"
PERIODS = (("2009-01-01","2012-12-31"),("2013-01-01","2016-12-31"),
           ("2017-01-01","2020-12-31"),("2021-01-01","2023-12-31"),
           ("2024-01-01","2026-11-29"))

def get_json(path):
    req=urllib.request.Request(BASE+path,headers={"User-Agent":"BTC_Composite-research/1.0","Accept":"application/json"})
    with urllib.request.urlopen(req,timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))

def fetch_all(series,index,length):
    out=[]
    for start in range(0,length,10000):
        end=min(length,start+10000)
        path=f"/api/series/{urllib.parse.quote(series,safe='')}/{urllib.parse.quote(index,safe='')}?start={start}&end={end}"
        obj=get_json(path)
        if not isinstance(obj,dict) or not isinstance(obj.get("data"),list) or len(obj["data"])!=end-start:
            raise ValueError(f"Invalid range {series}/{index}")
        out.extend(obj["data"]); time.sleep(0.15)
    return out

def read_csv(path):
    out={}
    with open(path,encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            d=row.get("date_utc","")[:10]
            if d: out[d]=row
    return out

def num(v):
    if v in (None,"","nan","NaN","null"): return None
    try: x=float(v)
    except (TypeError,ValueError): return None
    return x if math.isfinite(x) else None

def day_at(i): return (date(2009,1,1)+timedelta(days=int(i))).isoformat()

def shifted(candidate,days):
    return {(date.fromisoformat(d)+timedelta(days=days)).isoformat():v for d,v in candidate.items()}

def compare(label,cand,ref,start=None,end=None):
    pairs=[(cand[d],ref[d]) for d in sorted(cand.keys()&ref.keys()) if cand[d] is not None and ref[d] is not None and (start is None or d>=start) and (end is None or d<=end)]
    if not pairs: return {"label":label,"n":0}
    nz=[(x,y) for x,y in pairs if abs(y)>1e-12]
    ape=[abs(x-y)/abs(y)*100 for x,y in nz]
    mx,my=statistics.mean(x for x,y in pairs),statistics.mean(y for x,y in pairs)
    sx,sy=statistics.pstdev([x for x,y in pairs]),statistics.pstdev([y for x,y in pairs])
    corr=None if not sx or not sy else sum((x-mx)*(y-my) for x,y in pairs)/(len(pairs)*sx*sy)
    return {"label":label,"n":len(pairs),"median_ape_pct":statistics.median(ape) if ape else None,
            "mean_ape_pct":statistics.mean(ape) if ape else None,"correlation":corr,
            "mean_bias_candidate_minus_reference":statistics.mean(x-y for x,y in pairs)}

def main():
    health=get_json("/health")
    if health.get("status")!="healthy" or int(health.get("blocks_behind",-1))!=0:
        raise SystemExit("Bitview unhealthy or behind")
    length=get_json("/api/series/coinbase_sum_24h_usd/day1/len")
    if not isinstance(length,int) or length<5000: raise SystemExit("Insufficient daily coverage")
    bv={day_at(i):num(v) for i,v in enumerate(fetch_all("coinbase_sum_24h_usd","day1",length))}
    aeth=read_csv(AETH_PATH); cm=read_csv(CM_PATH)
    aeth_ref={d:num(r.get("miners_revenue_usd")) for d,r in aeth.items()}
    cm_ref={}
    for d,r in cm.items():
        issuance,fees,price=num(r.get("IssTotUSD")),num(r.get("FeeTotNtv")),num(r.get("PriceUSD"))
        if issuance is not None and fees is not None and price is not None: cm_ref[d]=issuance+fees*price
    results=[]
    for refname,ref in (("Aethereal revenue USD",aeth_ref),("Coin Metrics derived revenue USD",cm_ref)):
        for shift in (-1,0,1):
            shifted_bv=shifted(bv,shift)
            results.append(compare(f"Bitview payout USD shifted {shift:+d} day vs {refname}",shifted_bv,ref))
    eras=[]
    for start,end in PERIODS:
        for refname,ref in (("Aethereal",aeth_ref),("Coin Metrics derived",cm_ref)):
            era={}
            for shift in (-1,0,1):
                era[str(shift)]=compare("shift",shifted(bv,shift),ref,start,end)
            eras.append({"era":f"{start[:4]}-{end[:4]}","reference":refname,"shifts":era})
    report={"purpose":"Exploratory alignment test: test whether one-day date shifts explain pre-2017 Bitview coinbase USD vs daily miner-revenue differences.",
            "attribution":"Bitview (bitview.space), CC BY 4.0","capture_utc":date.today().isoformat(),
            "health":{"status":health.get("status"),"blocks_behind":health.get("blocks_behind")},
            "coverage":{"bitview_days":len(bv),"first":min(bv) if bv else None,"last":max(bv) if bv else None},
            "overall":results,"era_comparisons":eras,
            "notes":["A one-day shift is only a diagnostic; the source series is a trailing 24-hour window, so shifting cannot recreate a block-time valuation convention.",
                     "Coin Metrics-derived USD revenue uses IssTotUSD + FeeTotNtv × PriceUSD from the local community snapshot.",
                     "No raw data, exact outlier dates, or downloadable series are printed or saved."]}
    print(json.dumps(report,indent=2,sort_keys=True))
    if any(r.get("n",0)<5000 for r in results): raise SystemExit("Matched coverage insufficient")

if __name__=="__main__": main()
