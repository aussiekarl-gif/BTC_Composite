# Fresh CDD Source Comparison — 30 Nov 2026

**Research-only.** No production code, Research 10 score, CDD series, or notifications changed.

## Purpose
Find a fresh raw CDD observation source with machine-readable daily history, transparent method, and acceptable parity against the current baseline. Freshness alone is insufficient for cumulative VDD / Terminal Price calculations.

## Candidate comparison

| Source | Latest public observation | Coverage/access | Status |
|---|---|---|---|
| OBM (baseline) | 24 Nov 2026 | Full daily history; accessible CSV; CC BY 4.0; parity-tested with BitcoinVero through 22 Sep | Keep baseline; delayed |
| Algoros | Public page says daily, own-node; current page reading observed 30 Nov, not a dated daily row | Method page says JSON at /data/<slug>.json; likely /data/cdd.json unverified; page states history 2011+ | Promising, retrieval/history/licence/parity unresolved |
| CoinGlass raw CDD | 28 Nov 2026: 23,051,344.6504 BTC-days | Page claims 6,539 points since 2009-01-03; raw export/API route not verified | Freshness candidate; machine access/parity unresolved |
| AskTheTape | Page reports 23,400,786 on 28 Nov; homepage separately reports 3,433,842 on 29 Nov | Full history claimed since 2009-01-03; outputs >=0.01 BTC; node extension since 23 Jul 2026; whole-history file export advertised, but pricing/access appears paid and free machine retrieval not confirmed | Fresh candidate; observed figures/pages need reconciliation; threshold and parity unresolved |
| Bitcoin by the Numbers | 25 Nov 2026 | CSV download advertised, actual download route inaccessible during audit; source rotation | Fresh candidate; retrieval and method parity unresolved |
| Newhedge | Recent page snapshot | CSV/XLS/JSON download buttons; direct file access failed; full export/API may be paid | Not verified machine access |
| Blocklytics | Public endpoint docs | API key required; date range, CSV/JSON supported, up to 100,000 rows | Could be viable if access/pricing allows; no integration |
| OnChainLab | 16 Oct 2026 | Full-history JSON/CSV advertised; own archive node | Too stale currently; method and parity audit required |
| BitcoinVero v2.0.0 | 23 Sep 2026 (partial day) | Verified accessible tagged CSV; CC BY 4.0 | Static parity benchmark, not fresh feed |

## Important metric differences

- **Raw CDD** counts age-days destroyed by spent outputs. It is sensitive to internal wallet/custody movements.
- **Entity-adjusted CDD** is a different metric; it filters recognized same-entity transfers and must not be substituted into the raw series.
- **AskTheTape's 0.01 BTC threshold** excludes smaller outputs. That can produce a materially different CDD series, especially in early history and periods with many small UTXOs. Do not assume parity with the raw full-output series.
- **Algoros** states it does not filter transfers between wallets of the same owner, but its public history begins in 2011 and its exact machine-readable CDD endpoint remains unverified.
- CoinGlass displays a recent raw CDD value, but the chart page alone does not prove the API route, licence, or reproducible historical export.

## Decision / next validation steps

1. Keep OBM as the Research 10 baseline; no splicing.
2. Test a direct, reproducible export for Algoros, CoinGlass and Bitcoin by the Numbers.
3. If export access is found, compare common dates against OBM and BitcoinVero, report date alignment, missing days, scale, max/median/mean absolute differences, and cumulative CDD drift.
4. Assess early-history gaps and their effect on cumulative VDD and Terminal Price before any source substitution.
5. Do not recalculate or promote the score until freshness, access, licence, history coverage, and method parity are verified.

## Public references

- Algoros CDD: https://algoros.ai/metrics/cdd/
- Algoros methodology: https://algoros.ai/methodology/
- CoinGlass raw CDD: https://www.coinglass.com/pro/onchain/bitcoin-daily-coin-days-destroyed
- AskTheTape CDD: https://askthetape.com/m/coin-days-destroyed/
- Bitcoin by the Numbers CDD: https://bitcoinbythenumbers.com/metrics/cdd/
- Newhedge CDD: https://ws.newhedge.io/bitcoin/coin-days-destroyed
- Blocklytics CDD API docs: https://docs.blocklytics.net/endpoints/cdd
- OnChainLab CDD: https://onchainlab.net/metrics/cdd
- BitcoinVero: https://bitcoinvero.com/metrics/utxo_cdd/

## Direct endpoint access test (30 Nov 2026)

- Algoros methodology identifies the JSON pattern `/data/<slug>.json`. Its CDD page links AlgoCharts with indicator code `oc_btc_bdd` (the displayed code appears to be a site-specific indicator identifier; do not assume it is the file slug). Candidate URLs tested via public web retrieval: `/data/cdd.json`, `/data/cdd.csv`, and `/data/oc_btc_bdd.json`. Retrieval returned inaccessible/error responses. Therefore no actual endpoint, CSV, or history was verified. The metric page reports daily updates and history 2011–, but current page's "Today" number is not a dated historical observation.
- Blocklytics CDD endpoint documented as `GET https://api.blocklytics.net/api/public/v1/cdd`, with day/block windows, from/to, limit up to 100,000, and JSON/CSV formats. Requires `x-api-key`; no key available for a test, so no data retrieved. This is not a free unauthenticated replacement.
- CoinGlass raw CDD page confirms 23,051,344.6504 BTC-days for 28 Nov 2026, but API access requires subscription/API key and plan-specific historical ranges. No free raw historical export verified.
- Bitcoin by the Numbers reports data through 25 Nov 2026 and advertises a CSV; page retrieval returned 403, so exact CSV endpoint and contents remain unverified.

**Conclusion:** no fresh candidate has yet passed direct machine-retrieval testing in this environment. This is an access-verification limitation, not evidence the files do not exist.

## Additional public dataset check: OBM

- Open Bitcoin Metrics (OBM) repository's raw CDD CSV is directly retrievable via GitHub raw.
- The currently published CSV's last observation is **2026-11-24** (verified by reading the file tail), so it is machine-accessible and recent, but it does not advance freshness beyond the existing OBM baseline used by Research 10.
- Dataset release is v0.1.0 and has no later release identified in this check. The metric is full-node/indexer-derived and includes a transparent script, metadata and limitations; retain as the reproducibility benchmark rather than treating it as a replacement or a newly fresh source.
- This retrieval test confirms raw file accessibility, not an independent replication or parity validation.

## OnChainLab endpoint discovery

- Confirmed the public JSON endpoint from the CDD page's download link: `https://onchainlab.net/data/series/cdd.json`. The page exposes a direct JSON link (web retrieval identifies the endpoint as JSON), so machine-readable access route is confirmed, although the payload could not be downloaded in this session through the available tools.
- The page's dated observation and series metadata still end **2026-10-16** (6,236 rows, 2009-01-12 to 2026-10-16). Thus it is reproducible access but currently stale, not a freshness solution. The direct CSV route `/data/all_metrics.csv` also exists, but our retrieval tool rejected CSV content.
- This is now a concrete public endpoint to test from the repository's CI or another environment with HTTP access, but it should not replace OBM until the actual file is downloaded, licensed/attributed appropriately, date gaps and parity measured, and early history assessed.
