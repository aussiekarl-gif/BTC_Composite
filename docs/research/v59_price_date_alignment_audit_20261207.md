# V5.9 prior-close input alignment audit — correction, 6 December 2026

## Correction to the 6 December comparison

The prior audit compared the V5.9 price for signal date D with the Cycle tape's same-date observed close D. That was the wrong reference for a point-in-time signal. The Cycle tape explicitly defines a forward-only signal for date D using YESTERDAY'S completed UTC close, stored as prior_btc_usd_close, with its date stored in signal_input_last_prior_close_date_utc.

The Blockchain.com market-price chart tick stamped at UTC midnight D represents the completed close of D−1. That is exactly the prior-close input required for a signal dated D. The V5.9 snapshot preserves the chart tick date D as its signal date and uses its value (the D−1 close). This is intentional and is consistent with the Cycle forward signal contract. It is not a stale-price defect or look-ahead leak.

## Current cross-tape verification

The V5.9 tape has 22 immutable observations through signal date 2026-12-05. The Cycle tape has 48 observations through 2026-12-05.

All ten latest V5.9 prices match the Cycle tape's prior_btc_usd_close for the same signal date within 0.20%; the ten matches are exact to the recorded cent. The Cycle input date is signal date minus one day for each of these rows.

Latest three:
| Signal date D | V5.9 price (D−1 close) | Cycle prior input date | Cycle prior_btc_usd_close | Cycle observed close D |
|---|---:|---|---:|---:|
| 3 Dec | 58,889.21 | 2 Dec | 58,889.21 | 52,926.48 |
| 4 Dec | 52,926.48 | 3 Dec | 52,926.48 | 45,185.08 |
| 5 Dec | 45,185.08 | 4 Dec | 45,185.08 | 43,020.45 |

The large difference from the same-date observed close is the subsequent daily price movement, not a cross-source discrepancy. The previous report's comparison against same-date close D incorrectly treated the outcome close as the signal input.

## Implications

- The V5.9 price input date is aligned to the prior-close signal contract.
- The prior-only walk-forward Power Law calculation does not show look-ahead from this timestamp convention.
- The V5.9 seven-day scorecard remains prospective but small-sample: 22 observations, 13 exact seven-day outcome pairs, and no matured 28-day or 84-day pairs. Its current BTC/AUD excess-over-5%-cash means are −3.86% (below-200WMA, n=10), −5.87% (below-to-plus-10%, n=13) and −3.66% (piecewise-tail 3x-mid, n=8). These are not evidence of an edge.
- The optional fields blockchain_market_price_to_realized_ratio and blockchain_vs_provider_close_gap_pct compare the D−1 Blockchain market average with a same-date D Explore21 close/realized-price reference. They are cross-date diagnostics and must not be interpreted as same-date source dispersion. The core price_to_realized_ratio uses the same-date Explore21 close and same-date realized price.
- Two matched Monday paper observations exist in the capped/uncapped shadow; no broker fills or executable ASX:IBIT quotes exist.

## Diagnostic behavior

The read-only audit now verifies the Cycle SHA-256 chain and the V5.9 date/capture invariants, then compares each V5.9 price with Cycle prior_btc_usd_close for the same signal date and checks that the Cycle input date is D−1. It does not compare the signal input with Cycle btc_usd_observed_close on D.

The audit writes only a separate JSON artifact in the existing V5.9 workflow. It never changes the V5.9 model, source tape, immutable observations, signal, sizing, portfolio, broker, Google Sheets or notification delivery. No backfills or historical rewrites.
