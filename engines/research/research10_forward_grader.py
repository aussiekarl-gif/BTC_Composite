"""Prospective Research10 forward-outcome grader. Research only; no trade logic."""
from __future__ import annotations
import argparse, csv, json
from datetime import date, timedelta
from pathlib import Path
from typing import Any

HORIZONS = (30, 90, 180, 365)
RISK_BUCKETS = ((0.0, 0.2), (0.2, 0.4), (0.4, 0.6), (0.6, 0.8), (0.8, 1.0000001))

def load_prices(path: Path) -> dict[date, float]:
    """Load daily BTC/AUD CSV with date and close/price columns."""
    prices: dict[date, float] = {}
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames: raise ValueError("Price CSV needs a header row")
        names = {name.lower().strip(): name for name in reader.fieldnames}
        date_col = names.get("date") or names.get("time")
        close_col = names.get("close") or names.get("price") or names.get("btc_aud")
        if not date_col or not close_col: raise ValueError("CSV must contain date and close (or price) columns")
        for row in reader:
            day = date.fromisoformat(row[date_col][:10])
            price = float(row[close_col])
            if price <= 0: raise ValueError(f"Non-positive BTC/AUD price on {day}")
            if day in prices: raise ValueError(f"Duplicate BTC/AUD price date: {day}")
            prices[day] = price
    if not prices: raise ValueError("Price CSV has no observations")
    return dict(sorted(prices.items()))

def grade_one(record: dict[str, Any], prices: dict[date, float], horizons: tuple[int, ...] = HORIZONS) -> dict[str, Any]:
    score_date = date.fromisoformat(record["score_date"])
    signal = record.get("signal", record)
    risk = float(signal["composite_risk"])
    if not 0 <= risk <= 1: raise ValueError("Risk score must be between zero and one")
    result = {"score_date": score_date.isoformat(), "composite_risk": risk,
              "signal_sha256": record.get("signal_sha256"), "graded_as_of": max(prices).isoformat(), "horizons": {}}
    for days in horizons:
        target = score_date + timedelta(days=days)
        required = [score_date + timedelta(days=i) for i in range(days + 1)]
        missing = [d for d in required if d not in prices]
        key = f"{days}d"
        if missing:
            result["horizons"][key] = {"status": "NOT_YET_COMPLETE" if target > max(prices) else "INCOMPLETE_PRICE_COVERAGE",
                "target_date": target.isoformat(), "missing_dates_count": len(missing),
                "first_missing_date": missing[0].isoformat(), "last_missing_date": missing[-1].isoformat()}
            continue
        path = [prices[d] for d in required]
        start, end, peak, drawdown = path[0], path[-1], path[0], 0.0
        for px in path:
            peak = max(peak, px)
            drawdown = min(drawdown, px / peak - 1.0)
        result["horizons"][key] = {"status": "COMPLETE", "target_date": target.isoformat(),
            "start_price_btc_aud": start, "end_price_btc_aud": end,
            "forward_return": end / start - 1.0, "max_drawdown": drawdown,
            "max_runup": max(path) / start - 1.0, "max_price_btc_aud": max(path), "min_price_btc_aud": min(path)}
    return result

def summarize(grades: list[dict[str, Any]]) -> dict[str, Any]:
    """Fixed risk buckets, completed outcomes only; no threshold optimization."""
    from statistics import median
    summary: dict[str, Any] = {"research_only": True, "horizons": {}}
    for horizon in HORIZONS:
        key = f"{horizon}d"
        rows = [g for g in grades if g["horizons"].get(key, {}).get("status") == "COMPLETE"]
        bands = []
        for lo, hi in RISK_BUCKETS:
            chosen = [g["horizons"][key] for g in rows if lo <= g["composite_risk"] < hi]
            bands.append({"risk_bucket": f"{lo:.1f}-{min(hi,1.0):.1f}", "n": len(chosen),
                "median_forward_return": median([o["forward_return"] for o in chosen]) if chosen else None,
                "median_max_drawdown": median([o["max_drawdown"] for o in chosen]) if chosen else None,
                "median_max_runup": median([o["max_runup"] for o in chosen]) if chosen else None})
        summary["horizons"][key] = {"n_complete": len(rows), "risk_buckets": bands}
    return summary

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--prices", type=Path, required=True, help="BTC/AUD daily CSV (date,close)")
    parser.add_argument("--grades", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    records = [json.loads(line) for line in args.ledger.read_text(encoding="utf-8").splitlines() if line.strip()]
    prices = load_prices(args.prices)
    grades = [grade_one(r, prices) for r in records]
    summary = summarize(grades)
    summary["price_data_last_date"] = max(prices).isoformat()
    summary["ledger_observations"] = len(records)
    args.grades.parent.mkdir(parents=True, exist_ok=True)
    args.grades.write_text(json.dumps(grades, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({"graded_records": len(grades), "summary": summary}, indent=2))
if __name__ == "__main__": main()
