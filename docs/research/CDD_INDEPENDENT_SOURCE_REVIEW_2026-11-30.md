# Independent CDD source review — 30 November 2026

## Purpose

Identify a genuinely independent, publicly inspectable daily raw CDD history to validate the manually acquired Bitcoin by the Numbers CSV and the OBM baseline. This is a source-access and methodology review only. No dataset, application code, Research10, Production, dashboard or notifications are changed.

## Candidate 1: Algoros — strongest fresh lead

- CDD page: https://algoros.ai/metrics/cdd/
- Methodology: https://algoros.ai/methodology/
- The provider states that it operates its own Bitcoin full node and an indexer that reads every block since 2009 and tracks each UTXO's creation and spend.
- Its CDD definition is the sum of BTC amount multiplied by age in days for outputs spent on a day. It measures age from the creating block to the spending block.
- The metric page labels the source as its own node, says daily data is updated after the 00:00 UTC close, and reports history from 2011 onward.
- The methodology says blocks are only booked after six confirmations and the running day is not published as a completed daily value.
- The page reports a 28 May 2024 maximum of approximately 518.3 million, closely matching the OBM and Bitcoin by the Numbers peak.
- It explicitly says it does not filter transfers between wallets of the same owner; custody/internal transfers can therefore create spikes.

### Access status

The provider's methodology says metric chart data is published as JSON at `/data/<slug>.json`, which implies `https://algoros.ai/data/cdd.json` for CDD. That exact endpoint could not be retrieved through the available research access path during this review. The chart and methodology are accessible, but a full raw-history download, checksum, row count and exact endpoint payload have not yet been verified.

### Assessment

Algoros is a credible independent producer candidate because it explicitly describes its own full-node/UTXO pipeline and does not copy other analytics providers. Its raw series must still be acquired and audited before it can be called a verified independent numerical cross-check. The formula is conceptually aligned with OBM, but day-boundary and block-time conventions may cause differences and must be compared empirically. Do not use the displayed current value alone as a substitute for the complete history.

## Candidate 2: OnChainLab — independent but stale

- CDD page: https://onchainlab.net/metrics/cdd
- About/methodology: https://onchainlab.net/about
- JSON endpoint advertised: https://onchainlab.net/data/series/cdd.json
- The provider says CDD is computed from its own archive node and UTXO lifecycle records, with a published full-history JSON/CSV.
- The page reports 6,236 daily rows from 2009-01-12 through 2026-10-16 and a maximum of 518,268,262 on 2024-05-28.
- As checked on 30 November 2026, the published series is stale by roughly six weeks. Direct JSON retrieval returned no usable payload through the available research access path.

### Assessment

OnChainLab appears to be an independent producer, but it cannot validate the most recent dates until its feed resumes. Its historical series may still be useful for a historical cross-check if the raw file can be retrieved and audited. Its own caveat notes raw CDD is heavy-tailed and suggests smoothed or normalized variants for trend analysis.

## Existing Bitcoin by the Numbers file: lineage reminder

The project-owner-supplied `data/cdd.csv` was downloaded from https://bitcoinbythenumbers.com/metrics/cdd/. The publisher's source disclosure identifies bitcoin-data.com as the upstream source for on-chain metrics, so this file is not independent of BGeometrics/bitcoin-data.com. It remains a separate candidate series, not a replacement for OBM. The prior audit records 5,941 overlapping observations, correlation 0.99759, median ratio 0.99485, and material tail discrepancies; see `CDD_BITCOINBYTHENUMBERS_DATA_AUDIT_2026-11-30.md`.

## Decision and next steps

1. Keep OBM as the documented baseline. Do not replace or splice it with the Bitcoin by the Numbers series.
2. Treat Algoros as the priority independent-source acquisition lead. Obtain the complete JSON/CSV, record retrieval date and checksum, and verify daily coverage, units, timestamps, missing dates, duplicate dates and values.
3. Compare Algoros vs OBM and Bitcoin by the Numbers over exact overlapping dates. Report correlation, ratios, tail discrepancies and named outlier dates.
4. Investigate daily bucket conventions, block-time age calculation, six-confirmation treatment and any genesis/early-history differences before interpreting residual differences as errors.
5. Revisit OnChainLab if its feed advances beyond 16 October 2026 or if a historical raw export can be acquired.
6. Do not change Research10, Production, dashboard signals or notifications until a source has passed provenance, completeness, reproducibility and discrepancy review.

## Public references

- Algoros CDD: https://algoros.ai/metrics/cdd/
- Algoros methodology: https://algoros.ai/methodology/
- OnChainLab CDD: https://onchainlab.net/metrics/cdd
- OnChainLab about/methodology: https://onchainlab.net/about
- OnChainLab CDD JSON: https://onchainlab.net/data/series/cdd.json
- Bitcoin by the Numbers CDD: https://bitcoinbythenumbers.com/metrics/cdd/
