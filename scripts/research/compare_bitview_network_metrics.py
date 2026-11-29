#!/usr/bin/env python3
"""Research-only Bitview matched-date comparisons; raw source values are never logged or saved."""
import csv
import json
import math
import statistics
import time
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta

BASE = "https://bitview.space"
ROOT = "data/research/cowen_onchain"
AETHEREAL_PATH = f"{ROOT}/bitcoin_network_daily_aethereal.csv"
COINMETRICS_PATH = f"{ROOT}/coinmetrics_btc_daily_community.csv"
BLOCK_CHUNK = 10_000
ATTRIBUTION = "Bitview (bitview.space), CC BY 4.0"


def get_json(path, retries=3):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "BTC_Composite-research/1.0", "Accept": "application/json"},
    )
    last = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as exc:
            last = exc
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Bitview API request failed after retries: {path}") from last


def get_length(series, index):
    value = get_json(f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}/len")
    if not isinstance(value, int) or value < 0:
        raise ValueError(f"Unexpected length response for {series}/{index}")
    return value


def fetch_range(series, index, start, end):
    path = f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}?start={start}&end={end}"
    obj = get_json(path)
    if not isinstance(obj, dict) or not isinstance(obj.get("data"), list):
        raise ValueError(f"Unexpected data response shape for {series}/{index}")
    values = obj["data"]
    if len(values) != end - start:
        raise ValueError(f"Range length mismatch for {series}/{index}: expected {end-start}, got {len(values)}")
    return values


def fetch_all(series, index, length, chunk_size=BLOCK_CHUNK):
    out = []
    for start in range(0, length, chunk_size):
        end = min(length, start + chunk_size)
        out.extend(fetch_range(series, index, start, end))
        time.sleep(0.15)  # Keep request rate modest; workflow is manual/PR only.
    if len(out) != length:
        raise ValueError(f"Full series length mismatch for {series}/{index}")
    return out


def read_rows(path):
    rows = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            day = row.get("date_utc", "")[:10]
            if day:
                rows[day] = row
    return rows


def number(value):
    if value in (None, "", "nan", "NaN", "null"):
        return None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def daily_index_to_date(i):
    return (date(2009, 1, 1) + timedelta(days=int(i))).isoformat()


def to_daily_map(values):
    return {daily_index_to_date(i): number(v) for i, v in enumerate(values)}


def compare(label, candidate, reference, reference_name, worst_limit=5):
    common = sorted(candidate.keys() & reference.keys())
    pairs = [(candidate[d], reference[d], d) for d in common if candidate[d] is not None and reference[d] is not None]
    if not pairs:
        return {"metric": label, "reference": reference_name, "matched": 0}
    x, y = [p[0] for p in pairs], [p[1] for p in pairs]
    mean_x, mean_y = statistics.mean(x), statistics.mean(y)
    sx, sy = statistics.pstdev(x), statistics.pstdev(y)
    corr = None if sx == 0 or sy == 0 else sum((a-mean_x)*(b-mean_y) for a,b in zip(x,y))/(len(x)*sx*sy)
    nonzero = [(a,b,d) for a,b,d in pairs if abs(b) > 1e-12]
    ape = [abs(a-b)/abs(b)*100 for a,b,d in nonzero]
    worst = sorted(((abs(a-b)/abs(b)*100, d, a, b) for a,b,d in nonzero), reverse=True)[:worst_limit]
    return {
        "metric": label,
        "reference": reference_name,
        "n": len(pairs),
        "first_date": pairs[0][2],
        "last_date": pairs[-1][2],
        "correlation": corr,
        "mean_ape_pct": statistics.mean(ape) if ape else None,
        "median_ape_pct": statistics.median(ape) if ape else None,
        "mae": statistics.mean(abs(a-b) for a,b,d in pairs),
        "rmse": math.sqrt(statistics.mean((a-b)**2 for a,b,d in pairs)),
        "mean_bias_candidate_minus_reference": statistics.mean(a-b for a,b,d in pairs),
        "zero_reference_excluded": len(pairs)-len(nonzero),
        "worst_ape_dates": [{"date": d, "ape_pct": err} for err,d,a,b in worst],
    }


def compare_shifted(label, candidate, reference, reference_name, offsets=(-2, -1, 0, 1, 2)):
    """Compare candidate daily series after shifting its date labels relative to reference."""
    results = []
    for offset in offsets:
        shifted = {}
        for day, value in candidate.items():
            try:
                shifted_day = (date.fromisoformat(day) - timedelta(days=offset)).isoformat()
            except ValueError:
                continue
            shifted[shifted_day] = value
        result = compare(f"{label} shift={offset:+d}d", shifted, reference, reference_name, worst_limit=0)
        results.append({
            "metric": label, "offset_days": offset,
            "n": result.get("n", 0),
            "correlation": result.get("correlation"),
            "median_ape_pct": result.get("median_ape_pct"),
            "mean_ape_pct": result.get("mean_ape_pct"),
            "mean_bias": result.get("mean_bias_candidate_minus_reference"),
        })
    valid = [r for r in results if r["median_ape_pct"] is not None]
    best_median = min(valid, key=lambda r:r["median_ape_pct"]) if valid else None
    best_mean = min(valid, key=lambda r:r["mean_ape_pct"]) if valid else None
    return {"label": label, "offsets": results,
            "best_median_ape_offset": best_median["offset_days"] if best_median else None,
            "best_mean_ape_offset": best_mean["offset_days"] if best_mean else None}


def main():
    health = get_json("/health")
    if health.get("status") != "healthy" or int(health.get("blocks_behind", -1)) != 0:
        raise SystemExit("Bitview is unhealthy or behind; comparison fails closed")
    aeth = read_rows(AETHEREAL_PATH)
    cm = read_rows(COINMETRICS_PATH)

    daily_len = get_length("fees_sum_24h", "day1")
    if daily_len < 5000:
        raise SystemExit(f"Unexpectedly short daily series: {daily_len}")
    daily_series = {
        "fees_btc": to_daily_map(fetch_all("fees_sum_24h", "day1", daily_len, chunk_size=10_000)),
        "fees_usd": to_daily_map(fetch_all("fees_sum_24h_usd", "day1", daily_len, chunk_size=10_000)),
        "coinbase_btc": to_daily_map(fetch_all("coinbase_sum_24h", "day1", daily_len, chunk_size=10_000)),
        "coinbase_usd": to_daily_map(fetch_all("coinbase_sum_24h_usd", "day1", daily_len, chunk_size=10_000)),
        "hashrate_hs": to_daily_map(fetch_all("hashrate", "day1", daily_len, chunk_size=10_000)),
    }

    tx_len = get_length("tx_count", "height")
    day_len = get_length("block_day1", "height")
    timestamp_len = get_length("timestamp", "height")
    tip = int(health.get("tip_height", -1))
    if not (tx_len == day_len == timestamp_len == tip + 1):
        raise SystemExit(f"Block series lengths disagree with tip: tx={tx_len}, day={day_len}, timestamp={timestamp_len}, tip={tip}")
    tx_counts = fetch_all("tx_count", "height", tx_len)
    block_days = fetch_all("block_day1", "height", day_len)
    tx_daily = {}
    for day_idx, tx in zip(block_days, tx_counts):
        day_idx, tx = number(day_idx), number(tx)
        if day_idx is None or tx is None or day_idx < 0 or tx < 0:
            continue
        day = daily_index_to_date(int(day_idx))
        tx_daily[day] = tx_daily.get(day, 0) + int(tx)

    aeth_fees = {d: number(r.get("fees_btc")) for d,r in aeth.items()}
    aeth_revenue = {d: number(r.get("miners_revenue_usd")) for d,r in aeth.items()}
    aeth_tx = {d: number(r.get("transactions")) for d,r in aeth.items()}
    aeth_hash = {d: number(r.get("hashrate_ths")) for d,r in aeth.items()}
    cm_fees = {d: number(r.get("FeeTotNtv")) for d,r in cm.items()}
    cm_revenue = {}
    cm_revenue_btc = {}
    for d, row in cm.items():
        issuance_usd, fees_ntv, price = number(row.get("IssTotUSD")), number(row.get("FeeTotNtv")), number(row.get("PriceUSD"))
        if issuance_usd is not None and fees_ntv is not None and price is not None:
            cm_revenue[d] = issuance_usd + fees_ntv * price
            if price > 0:
                cm_revenue_btc[d] = issuance_usd / price + fees_ntv

    # Bitview hash rate is hashes/second; convert to TH/s to match Aethereal.
    bitview_hash_ths = {d: v/1e12 if v is not None else None for d,v in daily_series["hashrate_hs"].items()}
    comparison_inputs = [
        ("Bitview rolling-24h fees BTC vs Aethereal daily fees BTC", daily_series["fees_btc"], aeth_fees, "Aethereal snapshot"),
        ("Bitview rolling-24h fees BTC vs Coin Metrics FeeTotNtv", daily_series["fees_btc"], cm_fees, "Coin Metrics Community"),
        ("Bitview rolling-24h fees USD vs Aethereal fees BTC x daily price (approx)", daily_series["fees_usd"], {d:(aeth_fees[d]*number(aeth[d].get("price_usd")) if aeth_fees.get(d) is not None and number(aeth[d].get("price_usd")) is not None else None) for d in aeth}, "Aethereal snapshot"),
        ("Bitview 24h coinbase payout USD vs Aethereal miner revenue", daily_series["coinbase_usd"], aeth_revenue, "Aethereal snapshot"),
        ("Bitview 24h coinbase payout USD vs Coin Metrics derived total miner revenue", daily_series["coinbase_usd"], cm_revenue, "Coin Metrics derived estimate"),
        ("Bitview 24h coinbase payout BTC vs Coin Metrics derived total miner revenue BTC", daily_series["coinbase_btc"], cm_revenue_btc, "Coin Metrics derived estimate"),
        ("Bitview daily hash rate TH/s vs Aethereal hash rate TH/s", bitview_hash_ths, aeth_hash, "Aethereal snapshot"),
        ("Bitview block-grouped UTC transactions/day vs Aethereal transactions/day", tx_daily, aeth_tx, "Aethereal snapshot"),
    ]
    comparisons = [compare(*item) for item in comparison_inputs]
    periods = (
        ("2009-01-01", "2012-12-31"),
        ("2013-01-01", "2016-12-31"),
        ("2017-01-01", "2020-12-31"),
        ("2021-01-01", "2023-12-31"),
        ("2024-01-01", "2026-11-29"),
    )
    period_comparisons = []
    for label, candidate, reference, reference_name in comparison_inputs:
        for start, end in periods:
            c_period = {d:v for d,v in candidate.items() if start <= d <= end}
            r_period = {d:v for d,v in reference.items() if start <= d <= end}
            period_comparisons.append(compare(f"{label} ({start[:4]}-{end[:4]})", c_period, r_period, reference_name, worst_limit=3))
    shift_inputs = [
        ("Fees BTC vs Aethereal", daily_series["fees_btc"], aeth_fees, "Aethereal"),
        ("Fees BTC vs Coin Metrics", daily_series["fees_btc"], cm_fees, "Coin Metrics"),
        ("Fees USD vs Aethereal approximate", daily_series["fees_usd"], {d:(aeth_fees[d]*number(aeth[d].get("price_usd")) if aeth_fees.get(d) is not None and number(aeth[d].get("price_usd")) is not None else None) for d in aeth}, "Aethereal"),
        ("Fees USD vs Coin Metrics derived", daily_series["fees_usd"], {d:(number(row.get("FeeTotNtv"))*number(row.get("PriceUSD")) if number(row.get("FeeTotNtv")) is not None and number(row.get("PriceUSD")) is not None else None) for d,row in cm.items()}, "Coin Metrics"),
        ("Miner payout USD vs Aethereal", daily_series["coinbase_usd"], aeth_revenue, "Aethereal"),
        ("Miner payout USD vs Coin Metrics derived", daily_series["coinbase_usd"], cm_revenue, "Coin Metrics"),
        ("Miner payout BTC vs Coin Metrics derived", daily_series["coinbase_btc"], cm_revenue_btc, "Coin Metrics"),
        ("Hashrate TH/s vs Aethereal", bitview_hash_ths, aeth_hash, "Aethereal"),
        ("Transactions/day vs Aethereal", tx_daily, aeth_tx, "Aethereal"),
    ]
    shift_analysis = [compare_shifted(*item) for item in shift_inputs]
    report = {
        "purpose": "Research-only matched-date quantitative source comparison. No integration or strategy changes.",
        "attribution": ATTRIBUTION,
        "capture_date_utc": date.today().isoformat(),
        "health": {"status": health.get("status"), "blocks_behind": health.get("blocks_behind"), "tip_height": tip},
        "coverage": {
            "daily_series_length": daily_len,
            "daily_series_start": "2009-01-01",
            "daily_series_end": daily_index_to_date(daily_len-1),
            "block_series_length": tx_len,
            "block_series_start_height": 0,
            "block_series_end_height": tip,
            "daily_transaction_days": len(tx_daily),
            "transaction_first_day": min(tx_daily) if tx_daily else None,
            "transaction_last_day": max(tx_daily) if tx_daily else None,
        },
        "comparisons": comparisons,
        "periods": [{"start": start, "end": end} for start, end in periods],
        "period_comparisons": period_comparisons,\n        "date_alignment_shift_analysis": shift_analysis,
        "method_notes": [
            "Bitview daily indexes represent UTC calendar periods, but fees and coinbase totals are trailing 24-hour windows sampled at the final block of the daily period; boundaries may differ from UTC-day totals in reference datasets.",
            "Transaction counts are summed from per-block tx_count using block_day1 UTC-day indexes.",
            "Hashrate values are converted from H/s to TH/s.",
            "Coin Metrics total miner revenue is derived as IssTotUSD + FeeTotNtv * PriceUSD; it is not a published total-revenue field.",
            "Percentage errors exclude zero reference values; exclusions are counted.",
            "Raw series values are downloaded transiently into runner memory, not logged, committed, or uploaded.",
            "Correlation/error metrics are descriptive only and do not establish source independence or equivalence.",
        ],
    }
    print(json.dumps(report, indent=2, sort_keys=True))
    if len(comparisons) != 8 or any(c.get("n", 0) < 1000 for c in comparisons[:7]):
        raise SystemExit("Insufficient matched coverage; report is not accepted")
    if comparisons[7].get("n", 0) < 1000:
        raise SystemExit("Insufficient matched transaction coverage")


if __name__ == "__main__":
    main()
