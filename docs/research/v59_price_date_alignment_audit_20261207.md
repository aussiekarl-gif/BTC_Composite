# V5.9 daily price-date alignment audit — 6 December 2026

## Scope

This is a read-only research diagnostic. It does not change Research V5.9, Production V5.8.2, Cycle Trading rules or signals, the real portfolio, Google Sheets, brokerage, the authoritative market-data master, or existing ntfy delivery. It does not rewrite immutable forward observations or backfill missing dates.

## Current prospective evidence

The research/v59-forward-tape branch contains 22 immutable observations through signal date 2026-12-05. The main Cycle close tape contains 48 observations through 2026-12-05.

A comparison of the latest ten V5.9 observations with the same-date and immediately preceding-date verified Cycle closes found:

- 8 rows matching the prior calendar day's Cycle close within 0.20%.
- 0 rows matching only the same-date Cycle close within 0.20%.
- 2 rows where both adjacent closes were within tolerance because the market moved little.
- 0 rows that established a same-date-only match.

The latest three rows are especially clear:

| V5.9 signal date | V5.9 BTC/USD | Cycle close same date | Same-date difference | Cycle close previous date | Previous-date difference |
|---|---:|---:|---:|---:|---:|
| 3 Dec | 58,889.21 | 52,926.48 | 11.2661% | 58,865.80 | 0.0398% |
| 4 Dec | 52,926.48 | 45,185.08 | 17.1326% | 52,926.48 | 0.0000% |
| 5 Dec | 45,185.08 | 43,020.45 | 5.0316% | 45,185.08 | 0.0000% |

The independent same-date Explore21 references in the V5.9 rows also disagree with the raw Blockchain chart values by 11.62%, 16.54% and 5.02% respectively.

## Interpretation

The existing historical timestamp audit in docs/research/btc_close_timestamp_alignment_evidence_20261018.md compared 41 dated Blockchain chart points with independent Kraken/archived closes. Re-dating a Blockchain chart point labelled D to the preceding completed UTC close D−1 reduced the maximum absolute discrepancy to approximately 0.053%, whereas same-label comparisons were materially worse.

The current prospective cross-tape comparison independently reproduces that pattern. The V5.9 snapshot code retains the raw Blockchain epoch date and labels it as the signal observation date. Its one-day capture-date check therefore validates the label, not the underlying market interval.

This is a source-date alignment defect, not evidence of look-ahead bias. The walk-forward Power Law fit remains prior-only, but its dated price inputs and resulting risk score are not decision-grade until the source-date convention is resolved.

## Current V5.9 forward scorecard — provisional

- 22 observations through 5 December.
- 13 exact seven-day outcome pairs.
- No matured 28-day or 84-day outcomes.
- Seven-day BTC/AUD excess over 5% cash: −3.86% for the below-200WMA gate, −5.87% for the below-to-plus-10% gate and −3.66% for the piecewise-tail 3x-mid shadow.
- Two matched prospective Monday paper observations only; no broker fills or executable ASX:IBIT quotes.

These results are provisional because the input price-date convention is not aligned. They must not be used to promote or compare investment signals.

## Diagnostic behavior

The new read-only audit verifies the Cycle tape's SHA-256 chain and the V5.9 tape's date/capture invariants, then compares each V5.9 price against the same and preceding Cycle close. It reports ambiguous adjacent closes rather than forcing a match. It writes only a separate audit JSON artifact; it never edits either source tape.

The audit is deliberately non-blocking and creates no issue, notification, order, signal or portfolio write. A future correction to V5.9 itself would require a separate, explicitly versioned decision and must preserve every existing immutable row unchanged.
