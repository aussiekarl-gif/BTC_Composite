# CDD dataset audit — Bitcoin by the Numbers (2026-11-30)

## Provenance

The repository's `data/cdd.csv` was manually downloaded by the project owner from the Bitcoin by the Numbers CDD page:

- https://bitcoinbythenumbers.com/metrics/cdd/
- Dataset commit in BTC_Composite: `d06aec21badc80b26009480ed4c855495bb83e3b`
- GitHub blob SHA-1: `5548bb1876deafd07b1352c4346ec52023f0062d`
- CSV header: `date,Coin Days Destroyed`
- Provider says data is fetched on a rotation and may trail the page build by a few days.
- Provider definition: for each spent output, coin amount multiplied by days since last movement, summed by day.
- The provider's source disclosure says on-chain metrics including CDD come from bitcoin-data.com; Bitcoin by the Numbers is therefore a publisher / distributor of this upstream series, not an independently reconstructed CDD source. BGeometrics' bitcoin-data.com API documentation identifies a dedicated `/v1/cdd` endpoint and says the free tier is limited to four years of history. This matters when selecting an independent third-party validation source.
- The provider warns that CDD movements are not synonymous with selling and large custody / wallet movements can dominate individual days.

## Structural audit

Programmatic audit of the file at the current repository main branch:

| Check | Result |
|---|---:|
| Rows | 5,942 |
| First observation | 2010-08-17 |
| Latest observation | 2026-11-25 |
| Date ordering | Sorted |
| Duplicate dates | 0 |
| Null / non-numeric / negative values | 0 |
| Missing calendar dates | 3 |
| Missing dates | 2025-01-19, 2025-01-20, 2025-03-30 |
| Minimum | 42,568.12 |
| Median | 6,091,697.83 |
| 90th percentile | 19,780,663.13 |
| 99th percentile | 58,056,589.12 |
| Maximum | 518,243,134.82 on 2024-05-28 |

Do not silently impute the three missing days as zero. Missing observations require source-specific confirmation or an explicit handling rule.

## Comparison with Open Bitcoin Metrics (OBM)

Compared with `obm_cdd_btcxdays_daily` (OBM v0.1.0), overlapping from 2010-08-17 through 2026-11-24:

- 5,941 overlapping daily observations.
- Pearson correlation: 0.99759.
- Median ratio (Bitcoin by the Numbers / OBM): 0.99485.
- 74.23% of dates are within 1% of each other.
- 5,294 / 5,941 (89.11%) of Bitcoin by the Numbers observations are below OBM.
- Ratio distribution: p10 0.98008; p90 1.00000; p1 0.73066; p99 1.00144.
- Ratio extremes: 0.01478 to 2.13329.

The very high correlation and median agreement are encouraging, but the tail discrepancies are material. Importantly, this is not an independent third-party confirmation of bitcoin-data.com: the publisher explicitly identifies bitcoin-data.com as its upstream source for on-chain metrics. Examples of large absolute differences (Bitcoin by the Numbers vs OBM, in BTC-days) include: 2024-11-22 6.73m vs 37.39m (ratio 0.180); 2024-12-09 9.69m vs 45.31m (0.214); 2025-03-28 2.79m vs 28.18m (0.099); 2025-12-08 6.07m vs 31.78m (0.191); and 2025-12-10 0.59m vs 30.73m (0.019). In contrast, the conspicuous 2024-05-28 peak agrees closely: 518.243m vs 518.269m (ratio 0.99995). These need targeted review before substituting or combining datasets.

## Research decision

**Status: promising candidate, not yet approved as a replacement or input to Research10.**

1. Keep OBM as the documented baseline for now.
2. Treat the Bitcoin by the Numbers file as a separate series; never splice the two.
3. Preserve the two missing dates as missing until verified.
4. Investigate the high-discrepancy dates and provider algorithm / UTC convention.
5. Validate against a third independent source where possible.
6. If accepted later, update source provenance, freshness, missing-date handling and the Research10 input contract explicitly. No Production changes.

## Notes on extreme values

Bitcoin by the Numbers reports a maximum CDD of approximately 518.24 million on 2024-05-28, consistent with the value in this file. The provider's own interpretation emphasizes that large CDD events can be custody / wallet movements and that raw single-day CDD has weak cycle-shape behavior; trend or normalized variants may be more appropriate than raw daily values for signal use.
