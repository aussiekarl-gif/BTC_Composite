#!/usr/bin/env python3
"""Low-volume Bitview endpoint/range validation. Never prints or stores raw series values."""
import json
import urllib.request
import urllib.parse

BASE = "https://bitview.space"
CANDIDATES = (
    ("tx_count", "height"),
    ("timestamp", "height"),
    ("block_day1", "height"),
    ("fees_sum_24h", "day1"),
    ("fees_sum_24h_usd", "day1"),
    ("coinbase_sum_24h", "day1"),
    ("coinbase_sum_24h_usd", "day1"),
    ("hashrate", "day1"),
)


def get_json(path):
    req = urllib.request.Request(
        BASE + path,
        headers={"User-Agent": "BTC_Composite-research/1.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=45) as response:
        return json.loads(response.read().decode("utf-8"))


def unwrap_values(obj):
    if isinstance(obj, list):
        return obj
    if isinstance(obj, dict):
        for key in ("data", "values", "series"):
            if key in obj and isinstance(obj[key], list):
                return obj[key]
    raise ValueError("Unexpected range-response JSON shape")


def main():
    health = get_json("/health")
    if health.get("status") != "healthy":
        raise SystemExit("Bitview health status is not healthy")
    results = []
    for series, index in CANDIDATES:
        base = f"/api/series/{urllib.parse.quote(series, safe='')}/{urllib.parse.quote(index, safe='')}"
        length = get_json(base + "/len")
        latest = get_json(base + "/latest")
        sample_start = max(0, length - 5)\n        sample_obj = get_json(base + f"?start={sample_start}&end={length}")
        samples = unwrap_values(sample_obj)
        if not isinstance(length, int) or length <= 0:
            raise SystemExit(f"Invalid length for {series}/{index}")
        if len(samples) > 5 or not samples:
            raise SystemExit(f"Invalid sample length for {series}/{index}: {len(samples)}")
        # Confirm latest endpoint agrees with last sampled value (numeric, null-safe).
        last_sample = samples[-1]
        latest_value = latest.get("value") if isinstance(latest, dict) and "value" in latest else latest
        if last_sample is not None and latest_value is not None:
            try:
                if float(last_sample) != float(latest_value):
                    raise SystemExit(f"Latest/range mismatch for {series}/{index}")
            except (TypeError, ValueError):
                if last_sample != latest_value:
                    raise SystemExit(f"Latest/range mismatch for {series}/{index}")
        results.append({
            "series": series, "index": index, "length": length,
            "latest_present": latest_value is not None,
            "sample_count": len(samples), "latest_matches_range": True,\n            "range_response_keys": sorted(sample_obj.keys()) if isinstance(sample_obj, dict) else ["array"],
        })
    print(json.dumps({
        "attribution": "Bitview (bitview.space), data license CC BY 4.0",
        "health": {"status": health.get("status"), "blocks_behind": health.get("blocks_behind"), "tip_height": health.get("tip_height")},
        "endpoint_validation": results,
        "raw_values_withheld": True,
        "note": "Sample values are validated in memory and not printed, stored, or uploaded.",
    }, indent=2, sort_keys=True))
    if len(results) != len(CANDIDATES):
        raise SystemExit("Candidate endpoint validation incomplete")

if __name__ == "__main__":
    main()
