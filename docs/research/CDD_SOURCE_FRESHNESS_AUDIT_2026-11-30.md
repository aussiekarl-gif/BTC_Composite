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
