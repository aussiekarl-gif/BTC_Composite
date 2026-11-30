# CDD three-source Terminal Price sensitivity — 30 November 2026

## Decision

The two project-owner-supplied CDD files have now been used in a parallel research calculation against the existing OBM baseline. **Keep OBM as the Research10 input for now. Keep Algoros as a separately labelled freshness comparison. Keep Bitcoin by the Numbers as a daily discrepancy monitor only. Do not average, splice, or zero-fill any source.**

The practical result is reassuring for Algoros: despite five newer observations, its Terminal Price risk percentile is unchanged from OBM at the latest comparable calculation. Bitcoin by the Numbers cannot support a continuous cumulative Terminal Price after its first missing day.

## Method

- CDD sources: OBM `data/research/cowen_onchain/obm_cdd_btcxdays_daily.csv`; Bitcoin by the Numbers/BGeometrics lineage `data/cdd.csv`; Algoros `data/algoroscdd.json`.
- Shared market inputs: the repository's Coin Metrics Community daily `PriceUSD` and `SplyCur` series. These inputs are held constant across CDD candidates.
- Value Days Destroyed (VDD): daily CDD multiplied by the same-day Coin Metrics BTC close in USD.
- Transferred Price: cumulative VDD divided by calendar market age (from 3 January 2009) and same-day circulating supply.
- Terminal Price: 21 times Transferred Price.
- Terminal Price risk input: BTC price / Terminal Price, ranked against the preceding 1,825 observations, with at least 365 prior observations. The current observation is excluded (same prior-only percentile convention as Research10).
- No missing CDD dates are imputed. A gap invalidates a continuous cumulative VDD/Terminal Price series from that date onward; the calculation is not restarted with an invented cumulative balance.

This is a controlled sensitivity calculation, not a change to the Research10 engine or a claim that the source providers are independent.

## Source coverage

| Source | Rows | First date | Last date | Use in this calculation |
|---|---:|---|---|---|
| OBM | 6,535 | 2009-01-03 | 2026-11-24 | Baseline |
| Bitcoin by the Numbers / BGeometrics | 5,942 | 2010-08-17 | 2026-11-25 | Continuous Terminal Price only through 2025-01-18 |
| Algoros | 5,583 | 2011-08-18 | 2026-11-29 | Full candidate history; five days newer than OBM |

Coin Metrics market inputs extend through 29 November 2026. The common three-source CDD overlap is 5,575 dates (18 August 2011–24 November 2026).

## Terminal Price results

### Latest baseline date: 24 November 2026

| Measure | OBM | Algoros |
|---|---:|---:|
| Daily CDD (BTC-days) | 17,637,233.641 | 17,637,234.000 |
| Cumulative VDD (USD) | 1,919,620,983,293,856 | 1,919,612,863,855,194 |
| Terminal Price (USD) | 306,639.94 | 306,638.64 |
| BTC price / Terminal Price | 0.19498652 | 0.19498735 |
| Prior-only risk percentile | 4.0022% | 4.0022% |

At the common cutoff, the Terminal Price differs by about **USD 1.30 (0.00042%)** and the risk percentile is identical. This is effectively no change to the Terminal Price component or its one-sixth contribution to the experimental six-metric score.

### Algoros freshness extension: 29 November 2026

Algoros' five additional days are calculable using the same Coin Metrics market inputs. On 29 November:

- CDD: 3,528,497.4 BTC-days
- Cumulative VDD: USD 1,924,161,535,435,186
- Terminal Price: USD 307,097.20
- BTC price / Terminal Price: 0.19431984
- Prior-only Terminal Price risk percentile: 4.0022%

This is a useful **candidate freshness reading**, not a reason to overwrite OBM. The provider's numerical lineage remains unverified because the shared history is effectively an exact mirror.

### Bitcoin by the Numbers: gap prevents a current cumulative result

The CSV's first missing calendar date is **19 January 2025** (followed by 20 January); a further missing date is 30 March 2025. No zero values were inserted.

On the last continuous date before the first gap, 18 January 2025:

| Measure | OBM | Bitcoin by the Numbers |
|---|---:|---:|
| Daily CDD (BTC-days) | 14,070,313.02 | 14,078,834.16 |
| Terminal Price (USD) | 184,675.25 | 181,527.03 |
| BTC price / Terminal Price | 0.56530671 | 0.57511080 |

The candidate's Terminal Price was about **1.71% lower** on that date. Because cumulative VDD cannot be carried across the missing dates without inventing data, the series is not valid for a continuous Terminal Price calculation from 19 January 2025 onward. Its daily CDD values remain useful for discrepancy monitoring.

## Research impact and decision

1. **Algoros vs OBM:** no material impact on the Terminal Price component at the common cutoff; the prior-only risk percentile is the same. Its newer 25–29 November values can be shown separately as a freshness candidate, with provenance and cutoff visible.
2. **Bitcoin by the Numbers:** meaningful historical daily discrepancies exist, and the first missing dates break cumulative VDD. Retain it as a diagnostic series, not as a Terminal Price input.
3. **Six-metric Research10:** do not change the existing OBM-based calculation. The Algoros comparison does not alter the Terminal Price percentile at the latest common date, so it does not alter the equal-weight six-metric composite there. The Bitcoin by the Numbers history cannot produce a valid current Terminal Price component.
4. **Closure:** no further CDD provider search is justified unless a future discrepancy changes the Research10 component materially or OBM freshness becomes inadequate.

## Scope

Research-only calculation and documentation. No CDD data was overwritten or spliced. No Research10 code, Production logic, dashboard signal, trade recommendation, or notification was changed.
