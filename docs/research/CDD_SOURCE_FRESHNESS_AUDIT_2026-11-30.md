# CDD Source Freshness & Replacement Audit

**Research date:** 2026-11-30 UTC  
**Purpose:** Identify a newer CDD feed than Open Bitcoin Metrics (OBM), without changing any research calculation or Production source.

## Current bottleneck

The current OBM daily CDD snapshot ends **2026-11-24**. The six-input Research 10 composite therefore has its latest complete score dated 2026-11-24. The refresh workflow ran successfully, but this is upstream observation lag, not failed retrieval.

CDD is used in cumulative Value Days Destroyed and Terminal Price, so replacing the source requires full-history comparability. A newer last point alone is insufficient.

## Candidate-source matrix

| Source | Observed freshness (public page) | Access/coverage | Method caveats | Decision |
|---|---|---|---|---|
| **Open Bitcoin Metrics (current)** | 24 Nov 2026 in our snapshot | Full daily history; CC BY 4.0; raw CSV | Baseline source; parity against BitcoinVero v2 verified through 22 Sep 2026 | Keep as benchmark |
| **CoinGlass public chart** | 26 Nov 2026 | Public chart shows value/history metadata; API/data export route not confirmed | Metric defined as BTC-days; 6,537 daily points since 2009-01-03; source identity/method details not established in our audit | Candidate for freshness cross-check only; do not automate yet |
| **Bitcoin by the Numbers (CDD CSV)** | 25 Nov 2026 | Public CSV download link; daily; source page says upstream on-chain metrics are fetched on a rotation | Their page says source is bitcoin-data.com/BGeometrics; exact CSV URL and unattended retrieval not verified. Vendor free API historical coverage is reported as limited to four years, so insufficient as full cumulative-history replacement without a separate full-history export | Investigate CSV endpoint and terms; no integration yet |
| **AskTheTape (daily CDD)** | 28 Nov 2026 | Free daily value/page; full file export/API access is described as Tape paid feature | Their own ledger excludes outputs below 0.01 BTC (~0.425% of live supply per page); source page documents a historical archive but native-node extension begins 16 Nov 2025. It is not directly parity-equivalent to OBM | Useful newest-value comparison only; not a replacement |
| **Newhedge CDD API** | Current daily feed advertised | Requires 24-character API token; endpoint returns full daily CDD history | API documentation states units BTC-days and daily UTC labels; terms limit data to informational/research/non-commercial use and explicitly disclaim decision-making use | No token in project; not an automatic public-source option |
| **BitcoinVero v2 CDD** | Through 23 Sep 2026 (final day partial) | Tagged full historical CSV; CC BY 4.0 within release scope | Partial last day and limited-validation release; exact CDD method includes documented accounting rules | Keep as independent parity reference; not fresh |

## Public readings captured for cross-checking

- CoinGlass: 26 Nov 2026, **10,601,023.6385 BTC-days**. The page reports previous-day 14.54M and full history since 2009-01-03.
- AskTheTape: 28 Nov 2026, **23,400,786 CDD**; its homepage/page also showed 29 Nov value **3,433,842**. It excludes outputs below 0.01 BTC, so these readings must not be treated as parity-equivalent.
- Bitcoin by the Numbers: page data through 25 Nov 2026; source notes upstream series are fetched on a rotation.
- Newhedge: API token required; endpoint definition uses BTC-days and UTC daily data.
- OBM snapshot: 24 Nov 2026; existing BitcoinVero-v2 parity test covers the verified common complete history through 22 Sep 2026.

## Proposed source-validation protocol (before any replacement)

1. Obtain a lawful, machine-readable, full-history CSV/API feed with stable daily UTC values and explicit units.
2. Validate date continuity, duplicates, zero values, missing rows, and source metadata.
3. Compare daily values against OBM and BitcoinVero v2 on common complete dates; quantify absolute/relative differences, outliers and cumulative differences.
4. Reconcile method boundaries (dust thresholds, timestamp age rules, coinbase/BIP30/overwrite handling, calendar-day convention, price independence).
5. Recompute cumulative VDD and Terminal Price from genesis on a separate research branch using the candidate feed. Never splice candidate and OBM values mid-series without a documented validated transition.
6. Report the effect on Terminal Price risk percentile and six-input composite over the common period and at the latest date. Keep source/version tags and all test results.
7. Only consider adoption after repeatable CI parity/freshness tests and explicit research review.

## Conclusion

No candidate currently meets all requirements for immediate automated replacement. AskTheTape is the newest public daily observation but has a material threshold-method difference and does not provide free CSV/API access. CoinGlass is two days ahead of OBM in the public display, but a machine-readable full-history route is not yet confirmed. Bitcoin by the Numbers exposes a CSV, but its upstream vendor/coverage/fetch endpoint needs investigation. Newhedge requires a token.

**Recommendation:** Keep OBM as the reproducible baseline; use public page readings as freshness cross-checks only. Continue investigating Bitcoin by the Numbers' CSV download endpoint and CoinGlass access. Do not alter the composite, score, or Production.


## Addendum — further candidates reviewed (30 Nov 2026)

| Candidate | Freshness / access | Findings | Decision |
|---|---|---|---|
| **ChainQuery CDD** | Public research page; production API is bearer-token gated; no public raw full-history CSV/API route verified | Method documented from own Bitcoin Core node, block verbosity 3 prevout data; CDD = input BTC × age using block timestamps, clamped negative ages to zero. Reports 100% chain scan through block 978,058 and large input count. | Promising independent full-chain implementation, but without an accessible daily raw history/export and independent parity test, not integrable yet. |
| **OnChainLab** | Free full-series JSON / full daily CSV advertised; last observed dataset date 16 Oct 2026 | Self-hosted archive node, but public dataset is stale. Its page and correction history document defects/recalculations including creation-height reconstruction, duplicate spends and age weighting corrections. | Excluded pending a fresh snapshot and independent full-history validation. |
| **Explore21** | Free CSV/API, no key; updated frequently; 18 metrics listed | Own-node data; point-in-time vintages with OpenTimestamps fingerprints are retained from 18 Nov 2026. Current metric catalog does not include raw CDD, but provides MVRV/MVRV-Z, Puell and related data. | Strong for point-in-time backtest hygiene and other metrics; not a CDD replacement. |
| **Blocklytics CDD** | API documented, key required; date filters, day/block granularity, CSV/JSON and up to 100,000 rows/request | Method is standard CDD; documentation confirms export controls. Pricing/access and a complete history acquisition test remain outstanding. | Candidate if access becomes practical; no integration. |
| **SatoshiBench recent CDD** | Public recent-block metric; endpoint for recent CDD JSON identified | Recent 144-block window, not full daily genesis-to-tip history. | Useful near-real-time cross-check only; not suitable for cumulative Terminal Price. |

### Newly observed independent public readings (not parity evidence)

- CoinGlass raw CDD: 26 Nov 2026, 10,601,023.6385 BTC-days.
- CoinGlass entity-adjusted CDD: 27 Nov 2026, 26,088,777.8079 BTC-days. Entity-adjusted methodology is not raw CDD and cannot replace it.
- AskTheTape: latest daily values shown through 29 Nov; threshold below 0.01 BTC remains material.
- ChainQuery reports its independent node method and chain scan, but its historical daily series has not been retrieved or compared.

These values are provider cross-checks only; dates, entity filters, dust thresholds, timestamp rules and aggregation methods differ. Never average them or treat their disagreement as a price signal.

### Backtest data-quality note

Explore21's point-in-time vintages/fingerprints are a useful pattern for future validation: freeze the data version used in each experiment and distinguish data available at the time from later revisions. The current CDD replacement blocker remains access to a fresh, full-history daily raw CDD series plus method-parity evidence.


### API access detail checked after the addendum

- **BGeometrics / bitcoin-data.com CDD API route:** `GET https://bitcoin-data.com/api/v1/cdd` (alternate documented base `https://api.bitcoin-data.com/v1/cdd`). The documentation says the token may be passed as a query parameter or Bearer header, supports date filters and pagination, and states the free tier's historical data is limited to the most recent four years; a subscription is required for full history. The free quota is 10 requests/hour and 15/day. Official docs: https://api.bitcoin-data.com/swagger-ui/index.html and https://bgeometrics.com/api/.
- **Decision:** Do not replace OBM with this API. The free tier does not provide the full history needed to rebuild Terminal Price from its origin. No anonymous endpoint, no full-history free CSV, and no method-parity export were verified in this audit.
- **Bitcoin by the Numbers:** The public CDD page advertises downloadable CSV and reports data through 25 Nov 2026, but the site blocks direct page retrieval in this environment (403). The exact CSV download URL and machine retrieval were not verified. Its documentation states on-chain data is sourced from bitcoin-data.com and rebuilt daily. Page: https://bitcoinbythenumbers.com/metrics/cdd/; source notes: https://bitcoinbythenumbers.com/learn/where-our-numbers-come-from/.

These are access findings, not evidence of CDD metric parity or signal usefulness.
