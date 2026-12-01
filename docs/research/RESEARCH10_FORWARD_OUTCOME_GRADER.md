# Research10 Forward Outcome Grader (research only)

This grader evaluates prospective Research10 scores against future BTC/AUD daily prices. It does not change the score, trading policy, Production model, or portfolio.

## Outcomes
For each recorded score and horizon (30/90/180/365 calendar days), it reports forward return from score-date close to target-date close, maximum peak-to-trough drawdown, maximum run-up relative to score-date close, price extrema and coverage status.

A horizon is graded only when every daily date from the score date through the exact target date is present. Missing data is flagged, not interpolated. Unfinished horizons are marked NOT_YET_COMPLETE; no outcomes are fabricated.

## Summary
Completed observations are grouped into fixed, predeclared composite-risk bands: 0.0–0.2, 0.2–0.4, 0.4–0.6, 0.6–0.8, and 0.8–1.0. Median metrics and sample counts are reported. No threshold optimization or trading recommendations are produced.

## Input prices
CSV columns: date,close (BTC/AUD daily closes). The provider, acquisition method and vintage must be documented before grading is scheduled. No provider is assumed by this module.

## Manual run
```bash
python -m engines.research.research10_forward_grader \
  --ledger data/research10_forward/daily_observations.jsonl \
  --prices data/btc_aud_daily.csv \
  --grades artifacts/research10_forward_grades.json \
  --summary artifacts/research10_forward_summary.json
```

Outputs are research evidence only. Source reliability, vintage, coverage and non-independent daily observations must be considered.
