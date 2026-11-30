# Research 10 — stale CDD score refresh note (30 Nov 2026)

**Status: calculated using the latest available CDD snapshot; stale and research-only.**

This refresh intentionally uses the existing Open Bitcoin Metrics (OBM) CDD series through **24 Nov 2026** rather than waiting for newer CDD. The six-input experimental risk score is therefore calculated as of 24 Nov, not 30 Nov, and must not be described as a current risk reading.

## Recalculated snapshot

- **Latest complete six-input score date:** 24 Nov 2026
- **Score age on 30 Nov:** 6 calendar days
- **Experimental six-input equal-weight risk:** **0.1707763 (≈ 0.171)**
- **CDD source:** Open Bitcoin Metrics raw CDD, daily BTC-days, through 24 Nov 2026; local snapshot retrieval metadata 30 Nov 2026 04:15:31 UTC.
- **Score classification:** STALE — RESEARCH ONLY; no trading signal or Production effect.

| Component | Raw value at 24 Nov | Prior-only risk percentile |
|---|---:|---:|
| Puell Multiple | 0.78649972 | 0.30246575 |
| MVRV | 1.125384 | 0.12986301 |
| MVRV Z-Score | 0.211916 | 0.13534247 |
| Transaction Fees (BTC) | 2.9152 | 0.14301370 |
| Price / Terminal Price | 0.19498652 | 0.04000000 |
| MCTC (Market Cap / reconstructed ThermoCap) | 11.94631504 | 0.27397260 |

Equal-weight arithmetic mean of the six percentiles = 0.1707762557.

## Calculation / freshness caveats

- Component risk percentiles rank the observation against strictly prior values only, with 1,825 prior observations in the rolling reference and a minimum of 365 prior observations; ties receive mid-rank.
- Terminal Price uses cumulative CDD × BTC price and the documented 21× transferred-price calculation. Its input history stops at the latest complete CDD date. It is not extrapolated or forward-filled.
- Other five inputs have newer observations, but no composite is formed from mixed latest dates. The latest complete common date remains 24 Nov because Terminal Price is CDD-dependent.
- This is an independent recalculation from the repository CSV snapshot and documented research implementation, not a live Streamlit execution. Values are consistent with the prior manual reconstruction, but verify on the refreshed local Research 10 page.
- Data source methods are not the proprietary Cowen indicator. The score is not a forecast, not an investable signal, and not Production.

## Decision

Use **0.171 as the latest available Research 10 score, dated 24 Nov 2026, with a six-day stale-data warning as of 30 Nov**. Keep OBM CDD as the baseline and wait for fresh source data; do not pretend the score is current or alter Production, DCA policy, or notifications.
