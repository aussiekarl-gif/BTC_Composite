# Bitview research fallback assessment and acceptance

Date: 2026-11-29  
Status: **Accepted for research-only fallback/corroboration, with metric-specific restrictions.**  
No Production source substitution or strategy integration is approved.

## Candidate source

Bitview (bitview.space) exposes series from its own Bitcoin node/index. Its public data terms state CC BY 4.0 attribution. The API has no key/signup in the tested endpoints; no availability SLA is assumed. Required attribution: **Bitview (bitview.space), CC BY 4.0**.

Research captures used only temporary CI runner memory. Raw series were not committed, logged, or uploaded as artifacts.

## Validation coverage

- Daily series coverage observed: 2009-01-01 to 2026-11-29 (6,542 days).
- Block-height coverage: 978,059 heights through 978,058 in the latest capture.
- API health: healthy, zero blocks behind.
- Date-alignment sensitivity: zero-day shift was best for all tested metrics; ±1-day shifts materially worsened error.
- Bitview `block_day1` grouping validated against Aethereal estimated blocks/day (`transactions / tx_per_block)): n=6,520; correlation 0.999930; median APE 0.000001586%; mean APE 0.027217%; mean bias -0.000009 blocks/day. Era median APEs remain below 0.00007%.

## Metric-level disposition

| Metric | Bitview series/method | Validation | Research disposition |
|---|---|---|---|
| Transactions/day | Sum per-block `tx_count` by UTC `block_day1` | vs Aethereal: n=6,520, corr 0.9999994, median APE 0%, mean APE 0.0291%; exact date alignment best | **Accept research fallback/corroboration** |
| Fees BTC/day | `fees_sum_24h` daily index; trailing 24-hour window | vs Aethereal: n=6,520, median APE 0.00204%, mean APE 0.678%; vs Coin Metrics median APE 1.264%, mean 2.186%. Date alignment zero best | **Accept research fallback/corroboration**, with rolling-window and outlier caveats |
| Hashrate | `hashrate` day1 index, H/s converted to TH/s | vs Aethereal: n=6,529, median APE 0.769%, mean 2.492%, corr 0.999936. Stronger parity from 2017 onward; early errors larger | **Accept research fallback/corroboration**, retain methodology note |
| Miner revenue/payout USD | `coinbase_sum_24h_usd`: actual coinbase outputs valued per block; trailing 24h | vs Aethereal: median APE 1.718%, mean 5.295%; vs Coin Metrics-derived revenue median 1.221%, mean 1.964%. Early Aethereal differences are material; post-2017 parity is much stronger | **Conditional research fallback from 2017 onward**. Pre-2017 not a drop-in substitute; keep CM/Aeth comparison and document actual-payout definition |
| BTC price | Not assessed for fallback | Daily price conventions and source lineage not validated in this work | **Not accepted** |

## Miner revenue details

Bitview's `coinbase`/coinbase USD series reflects actual coinbase outputs, while Aethereal documents revenue as block rewards plus fees in USD. The 144-block/day formula test was not confirmed: Aethereal revenue vs 144 × subsidy + fees had median APE 10.21%, mean 15.70%.

Using actual daily blocks + subsidy + fees as a diagnostic improved Aethereal comparison to median APE 2.313%, mean 6.233%; era median APE was 5.00% (2009–12), 9.37% (2013–16), 1.53% (2017–20), 1.03% (2021–23), and 2.00% (2024–26). Actual Bitview coinbase payout USD vs actual-block formula had median APE 1.221%, mean 2.131%.

This supports Bitview actual payout data, but pre-2017 Aethereal revenue methodology/price differences remain unresolved.

## Usage guardrails

1. Use Bitview as a research-only alternate/cross-check for transactions, fees, and hashrate when Aethereal is unavailable.
2. For miner-revenue USD, use Bitview as a research alternate only from 2017 onward and label it actual coinbase payout. Before 2017, do not substitute silently; retain Coin Metrics-derived/Aethereal comparison and caveat the mismatch.
3. No price substitution, Production signal/sizing changes, dashboard changes, or notification changes.
4. Fail closed on stale/unhealthy/missing series. Never silently substitute data.
5. Attribution is required in any report/chart that displays Bitview data.
6. No raw series data commits or artifact redistribution without separate terms review.
7. Before any Production use, require explicit approval, source failure/rollback tests, and forward validation (recommended 30–60 days) of freshness, schema stability, and metric parity.

## Research PRs

- #421 metadata discovery
- #423 endpoint/range validation
- #424 matched-date quantitative comparison
- #425 era-stratified comparison
- #426 date-alignment sensitivity
- #427 selected outlier diagnostics
- #428 miner-revenue 144-block formula test
- #429 actual-block revenue formula test
- #431 block-day grouping validation

All are research-only; no Production or strategy changes.
