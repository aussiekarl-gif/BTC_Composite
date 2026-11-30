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


## Cross-check of published extreme days (not a full-series comparison)

The Algoros CDD page independently names three largest observations: 518.3m on 28 May 2024, 420.0m on 4 July 2025 and 397.5m on 4 December 2018. These rounded values agree with both repository series on those dates:

| UTC date | Bitcoin by the Numbers CSV | OBM CSV | Algoros published value |
|---|---:|---:|---:|
| 2024-05-28 | 518,243,134.82 | 518,269,161.94 | 518.3m |
| 2025-07-04 | 419,934,048.80 | 419,951,017.96 | 420.0m |
| 2018-12-04 | 397,370,509.67 | 397,454,113.92 | 397.5m |

Additional large historical dates published by Algoros also agree at the displayed precision: 12 November 2017 (186.3m) and 23 November 2022 (86.6m). The two local CSV series agree extremely closely on these selected event days.

This is encouraging evidence that Algoros' independent node calculation captures the same major CDD events. It is not a numerical validation of its full daily history: the figures above are rounded values selected from the provider's explanatory text, not a downloaded raw dataset. Do not treat this small, event-selected sample as an independent correlation or parity test.

## Important bucket-convention difference

Algoros defines coin age from the timestamp of the output's creating block to the timestamp of its spending block. It waits for six confirmations before booking blocks and publishes completed days after the 00:00 UTC close. OBM documents UTC calendar-day aggregation. These conventions are conceptually compatible but can allocate marginal coin-days differently around block/day boundaries, and six-confirmation finality can affect the most recent completed observations. The raw-series comparison must document these differences rather than assume every daily residual is a source error.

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


## Raw Algoros JSON audit — 30 November 2026 (supersedes the access-status and independence assessment above)

The repository now contains the raw provider payload at `data/algoroscdd.json`. It was fetched and parsed successfully from the repository on 30 November 2026.

### File structure and coverage

- JSON metric name: `cdd`; `sample` is `false`.
- 5,583 points, each shaped as [UTC date, BTC price, CDD].
- First date: 2011-08-18. Last date: 2026-11-29.
- All 5,583 dates are valid, strictly daily and without gaps or duplicate dates.
- Five dates extend beyond the current OBM CSV cutoff of 2026-11-24: 25–29 November 2026.
- The file's CDD values are in BTC-days. The accompanying price field is not part of the CDD calculation comparison.

### Numerical comparison with OBM

On the 5,578 common dates from 2011-08-18 through 2026-11-24:

- Pearson correlation is effectively 1.000000.
- Median Algoros/OBM ratio is 0.9999999998.
- 1st–99th percentile of the relative difference is approximately -0.0000035% to +0.0000037%.
- Maximum absolute difference is only 4.81 BTC-days, against daily observations that can exceed hundreds of millions.
- Every overlapping observation is within 0.01% of OBM.

This is not merely broad agreement between independent calculations. The two daily series are numerically indistinguishable at practical analytical precision across the entire overlap. Algoros values appear to be OBM values rounded for publication (the JSON uses fewer decimal places). This does not prove the provider copied OBM: its public methodology claims an independently operated full-node pipeline. However, the raw values provide no independent numerical corroboration of OBM. The source lineage therefore remains unverified and must not be represented as an independent validation source.

### Latest five days and Bitcoin by the Numbers

Algoros supplies 25–29 November, beyond the OBM file cutoff. Its 25 November CDD is 17,527,519 versus 17,524,285.36 in the Bitcoin by the Numbers CSV (difference about 0.018%). The remaining four dates have no matching observations in the current Bitcoin by the Numbers file. These five additional values improve recency but do not establish independent lineage or justify replacing the baseline.

### Revised source decision

1. The earlier statement that Algoros is the priority *independent numerical cross-check* is withdrawn. Keep its provider methodology claim on record, but label numerical independence as unverified.
2. Treat `data/algoroscdd.json` as a near-exact mirror of the OBM CDD series over the shared history, not as an independent validation dataset.
3. Do not replace OBM or combine the two series. The five newer Algoros observations may be retained as a separately labelled freshness candidate, but should not silently extend or overwrite OBM until provenance and update reliability are established.
4. The Bitcoin by the Numbers/BGeometrics file remains a separate numerical lineage candidate, but has its own material daily discrepancies and missing dates; it is not yet approved as a replacement.
5. No Research10, Production, dashboard, signal, or notification changes are authorised by this audit.



## Follow-on source-independence assessment — 30 November 2026

The raw Algoros comparison changes how the existing cross-provider checks should be interpreted.

### BitcoinVero is not currently independent numerical corroboration either

The repository's existing regression test, `tests/test_cdd_cross_provider_parity.py`, compares the pinned BitcoinVero v2 CSV with OBM on at least 6,400 complete common dates. It requires:
- maximum daily absolute difference no greater than 0.0001 BTC-days; and
- cumulative absolute difference no greater than 0.001 BTC-days.

That is effectively exact numerical parity, not merely similar methodology. BitcoinVero v2 remains useful as a pinned reproducibility/regression fixture, but it should not be described as an independent numerical cross-check of OBM unless its upstream data lineage is established separately. Its final date is partial (2026-09-23), so it is not a current feed in any case.

### Current source-lineage picture

| Candidate | Numerical relationship to OBM | Independence conclusion | Practical role |
|---|---|---|---|
| OBM | Baseline | Primary documented source | Keep baseline |
| Algoros | Near-exact mirror over 5,578 dates; five newer days | Independent calculation claimed by provider, but numerical lineage unverified | Freshness candidate only; not corroboration |
| BitcoinVero v2 | Regression test enforces near-exact parity over 6,400+ dates | Independent numerical lineage not demonstrated | Pinned regression fixture only |
| Bitcoin by the Numbers / BGeometrics | Strong correlation but material daily tail discrepancies and missing dates | Separate numerical series; provenance traces to BGeometrics, not independent from that lineage | Research candidate; not approved |
| OnChainLab | No raw payload comparison completed | Provider claims own archive-node/UTXO reconstruction; strongest outstanding historical independent-source candidate, but stale to 2026-10-16 and reuse terms unresolved | Investigate only; no integration |
| ChainQuery | No daily raw payload acquired | Own Bitcoin Core method claimed; API gated | Access-dependent candidate |

### Next acquisition priority

1. **OnChainLab:** obtain the actual JSON/CSV payload from its public endpoints in an environment that can retrieve the bytes. Record checksum, retrieval timestamp, licence/terms, schema, row count, date coverage, gaps, and methodology version. Its reported historical correction/reconstruction caveats must be reviewed before treating it as a benchmark.
2. **ChainQuery / Blocklytics:** only pursue if an affordable lawful full-history export can be obtained. A recent chart value or an API requiring a paid key is not enough.
3. **Bitcoin by the Numbers/BGeometrics:** retain the existing separate-series discrepancy analysis; do not call it independent from BGeometrics, and do not silently fill its missing days.
4. Do not spend further effort treating exact-parity datasets as independent confirmation. Require source-lineage evidence and full-history numerical comparison before promoting any candidate.

No dataset, model, Research10, Production, dashboard, signal, or notification changes are made by this assessment.


## OnChainLab correction-history and integrity review — 30 November 2026

The OnChainLab public CDD page and its correction log were reviewed after prioritising it as the next raw-history candidate.

### What the provider claims

OnChainLab describes CDD as the sum of `value_btc × holding_days` across outputs spent each day. It says the history is computed from its own full-archive Bitcoin node, with UTXO creation and spend records joined and rolled into daily aggregates. The page advertises a free JSON series and a full daily CSV, and reports 6,236 CDD rows from 2009-01-12 through 2026-10-16. The current published CDD reading is 10,152,215.85 on 16 October 2026.

### Material correction history — this is a validation risk, not a footnote

OnChainLab's own anchored track-record/correction page discloses two significant CDD-related failures:

1. **5 July 2026 correction:** historical creation heights had been quantized to 10,000-block floors, about 11% of spent outpoints were duplicated, and CDD had been computed as an unweighted sum of ages rather than value-weighted coin-days. The provider reports cumulative CDD falling from 2.52e11 to 5.77e10 after rebuilding the creation leg, deduplicating outpoints and re-aggregating.
2. **26 September 2026 correction:** the daily pipeline had reintroduced the same families of defects after the July repair. The provider reports roughly 0.7% of spent outputs counted twice and daily CDD again written as an unweighted age sum from 3 July onward; it reports rebuilding the affected range and fixing the daily pipeline.

These disclosures are unusually useful transparency, but they materially increase the burden of proof. A provider's own archive-node claim does not establish that its published series is correct, stable or independently reproducible. The corrections also mean that a simple whole-history parity result could mix different historical vintages unless the dataset version and correction boundaries are identified.

### Cryptographic integrity is not metric correctness

OnChainLab publishes a Merkle commitment for its daily dataset and OpenTimestamps-anchored signal records. Those mechanisms can help verify that a retrieved file matches a committed publication and that a signal record existed by a given time. They do not, by themselves, prove that the underlying UTXO reconstruction, spend deduplication, age weighting, or daily aggregation is correct.

### Updated decision

- Keep OnChainLab as a **high-priority independent-method candidate**, but downgrade it from "strongest outstanding benchmark" to **unvalidated candidate with material disclosed historical pipeline defects**.
- Do not import its CDD into Research10, splice it onto OBM, or use it to extend cumulative VDD/Terminal Price.
- Before numerical comparison, acquire the actual JSON and/or CSV bytes and preserve a checksum and retrieval timestamp. Confirm whether the downloaded snapshot includes both July and September corrections and whether any later revisions exist.
- Validate schema, date continuity, duplicate dates, null/zero handling, units, partial-day status, and daily cutoff. Check the dataset commitment against the exact retrieved bytes if the provider documents a reproducible verifier.
- Reconstruct independent spot checks from raw transactions for selected dates, including dates before/after both correction boundaries and high-CDD extremes. Check value weighting, creation height/time, duplicate outpoints, spend height/time, and cumulative CDD not exceeding cumulative coin-days created.
- Only after those checks, compare the corrected common history with OBM and BitcoinVero, separating daily parity from source-lineage independence.

No data, model, Research10, Production, dashboard, signal, or notification changes are made by this review.


## OnChainLab download and verifier-scope follow-up — 30 November 2026

### Public download endpoints confirmed

The CDD metric page links directly to:
- `/data/series/cdd.json` — standalone CDD series.
- `/data/all_metrics.csv` — full daily metrics CSV.

The CDD page advertises 6,236 rows from 2009-01-12 through 2026-10-16. The JSON endpoint is discoverable, but the available browser retrieval returned no readable payload; the CSV endpoint rejected the browser's CSV content-type handling. A direct runtime retrieval attempt was also blocked by unavailable DNS/network access. Therefore, no bytes, checksum, or exact current payload have yet been acquired. This is a retrieval limitation, not evidence that the files are absent.

### Published verifier reviewed

The provider's downloadable `verify_trust_suite.py` is a 102-line Python standard-library script. It verifies:
1. the hash chain in `data/signal_log.jsonl`; and
2. a Merkle root computed from rows in `data/all_metrics.csv`, compared with `data/dataset_integrity.json`.

It also prints OpenTimestamps verification commands for signal-record proofs.

Important limitation: this verifier checks file consistency against the provider's published commitment. It does **not** independently recompute CDD from raw Bitcoin transactions or validate UTXO creation/spend joins, value weighting, duplicate handling, day bucketing, or the correctness of the published CDD values. A matching Merkle root proves that the downloaded CSV matches the committed CSV, not that the metric is correct.

The verifier's CSV normalization removes carriage returns and hashes each row; when used, preserve the exact downloaded file and record its SHA-256 separately as well as the verifier result.

### Correction-log presentation inconsistency

The dedicated `/corrections` page currently says “No corrections on record yet,” while the anchored track-record page contains detailed July 5 and September 26, 2026 correction entries for CDD and related metrics. These pages therefore present inconsistent correction status. For this review, the detailed dated disclosures on the anchored track-record page are retained as material evidence; the discrepancy itself should be resolved or explained by the provider before relying on a claimed clean correction history.

### Acquisition decision

The source remains **not acquired and not validated**. No numerical comparison can be responsibly run until the actual CDD JSON or CSV bytes are obtained. The next practical acquisition route is a user-supplied download of the JSON/CSV (or a later environment with working outbound retrieval), after which:
- save original bytes and SHA-256;
- run the provider verifier against the matching all-metrics CSV and integrity manifest;
- separately test the CDD values against independent transaction-level spot reconstructions and the OBM baseline;
- record retrieval date, dataset vintage, row count, date range, gaps and duplicate dates.

No project data, Research10, Production, dashboard, signal, or notification changes are made by this follow-up.


## OnChainLab freshness-claim check — 30 November 2026

A fresh read of the public CDD page and site home page confirms that the published CDD series still ends on **16 October 2026**. The CDD page reports 6,236 daily rows from 12 January 2009 to 16 October 2026 and labels the series as refreshed every day. The home page likewise reports the whole dataset as of 16 October 2026. On 30 November this is a 45-day-old cutoff, not a current daily feed.

This matters separately from the calculation-correction risk: even if the historical series were eventually validated, its current public snapshot is not suitable as a live freshness extension to OBM (whose current file cutoff is 24 November in this project). The page's claim of daily refresh and the visible 16 October cutoff are in tension. The raw JSON endpoint responds as JSON at the URL level, but the browser exposes no readable body; no actual payload or checksum has been acquired.

**Decision:** classify OnChainLab as a potentially useful historical independent-method research candidate only, not a live feed. Before further work, require the provider to publish a newer snapshot or explain why the visible daily-refresh statement coexists with a 16 October data cutoff. The correction-history and independent correctness checks remain mandatory.

No project data, model, Research10, Production, dashboard, signal, or notification changes are made.


## Use of the two project-owner-supplied CDD datasets — three-way comparison (30 November 2026)

The project already contains two additional daily CDD files supplied by the project owner. They should be actively used as research comparison series; the fact that they are not yet approved replacements for OBM is not a reason to leave them unused.

### Files and coverage

| Series | Repository file | Rows | Date range | Latest relative to OBM |
|---|---|---:|---|---|
| OBM baseline | `data/research/cowen_onchain/obm_cdd_btcxdays_daily.csv` | 6,535 | 2009-01-03 to 2026-11-24 | Baseline |
| Bitcoin by the Numbers / BGeometrics lineage | `data/cdd.csv` | 5,942 | 2010-08-17 to 2026-11-25 | One day newer |
| Algoros | `data/algoroscdd.json` | 5,583 | 2011-08-18 to 2026-11-29 | Five days newer |

The three files have **5,575 common dates** (2011-08-18 through 2026-11-24).

### Numerical comparison on the common dates

| Comparison | Pearson correlation | Median candidate / OBM ratio | Observations within 0.01% |
|---|---:|---:|---:|
| Algoros vs OBM | 1.000000 (floating-point) | 0.99999999984 | 5,575 / 5,575 |
| Bitcoin by the Numbers vs OBM | 0.997546 | 0.994729 | 837 / 5,575 |

For Algoros vs OBM, the maximum absolute daily difference over all 5,575 common observations is only **4.8012 BTC-days**. This is effectively exact numerical parity at the scale of the series. The close agreement is consistent with rounding or a shared upstream data lineage; it does not establish independent numerical corroboration. Algoros's separately claimed full-node methodology remains recorded, but its numerical independence is unproven.

Bitcoin by the Numbers is useful as a second published series and a diagnostic: it has a high overall correlation, but meaningful day-level differences and tail discrepancies. Its publisher identifies bitcoin-data.com/BGeometrics as the upstream source, so it is not independent of that lineage. Its three missing calendar dates (2025-01-19, 2025-01-20, 2025-03-30) must remain missing, not be silently filled with zero.

### How these datasets should be used now

1. **Keep all three series separately labelled in Research.** Show common-date coverage, freshness, missing dates, daily absolute/relative differences, cumulative differences, and largest discrepancies. Do not average the providers.
2. **Use Algoros as a near-current comparison candidate.** Its 25–29 November observations extend five days beyond OBM. Preserve them in a separate candidate series with source and retrieval vintage. Do not silently append them to OBM's cumulative CDD/VDD or Terminal Price until the lineage and daily cutoff are resolved.
3. **Use Bitcoin by the Numbers as a discrepancy monitor.** Investigate large daily deviations and missing dates; do not use its values to patch OBM.
4. **Run parallel research calculations** for cumulative VDD and Terminal Price on each complete, internally consistent series where coverage permits. Label outputs by source. Quantify the impact on the Terminal Price ratio, prior-only percentile, and Research10 score; do not change the six-metric composite or any live signal from this comparison alone.
5. **Preserve the existing OBM baseline** for the current Research10 calculation pending a documented source decision. The two supplied files are now explicitly approved for offline research comparison, not for production substitution.

### Data freshness observations

- Bitcoin by the Numbers ends 25 November, one day after the current OBM file.
- Algoros ends 29 November, five days after the current OBM file.
- The five Algoros tail values are: 25 Nov 17,527,519; 26 Nov 13,025,809; 27 Nov 18,372,558; 28 Nov 23,529,262; 29 Nov 3,528,497.4 BTC-days.
- These newer observations are useful for a clearly labelled candidate freshness view, but their freshness alone does not prove completeness, finality, or independent source lineage.

**Scope:** this is a data-use and comparison decision only. No OBM rows are overwritten, no sources are spliced, and no Research10, Production, dashboard signal, or notification calculation is changed.
