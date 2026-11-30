# CDD Fresh Source Access Round 3 — 30 Nov 2026

**Research-only:** no code, CDD values, Research 10 score, Production signal, datasets, or notifications changed.

## New findings

### BitcoinVero v2.0.0 — publication announcement is new, underlying CDD is still stale
- The v2.0.0 release announcement is dated 21 Nov 2026 and offers a tagged full daily CSV, SHA-256, and method passport.
- The CDD page explicitly identifies the dataset anchor as 2009-01-03 through 2026-09-23, with the final UTC day partial. It is a static snapshot, not live.
- Its data-validation status is described as limited and uncertified. Producer/source review is not a complete independent FULL_HISTORY validation.
- Public raw CSV URL: `https://gitlab.com/bitcoinvero/bitcoinvero-data/-/raw/v2.0.0/data/onchain/utxo_cdd.csv`
- The current retrieval environment could not download the file. This does not negate the public URL, but local parity testing cannot be done here.
- Therefore, BitcoinVero v2 is a useful documented comparison series, not a fresh-data solution.

### Algoros — verified current page, endpoint still unresolved
- Page accessed 30 Nov 2026 and shows a current CDD value, daily update after UTC close, own full node, six-confirmation policy, and claimed history from 2011.
- It explicitly does not filter same-owner transfers and notes raw CDD is not supply-adjusted.
- The site says chart data is published in JSON using a `/data/<slug>.json` pattern; actual CDD slug/payload has not been verified.
- Fresh page content does not count as verified raw-data access.

### ChainQuery — own node and full scan, API is commercial/authenticated
- Current report claims 100% chain scan, own Bitcoin Core node, full-genesis backfill, and documented block-level CDD methodology.
- The CDD API is bearer-gated and listed as authenticated commercial. Fresh chart values are useful as a reference, but no accessible raw daily file/API is verified.
- ChainQuery is a promising independent node-derived validation source if access can be obtained.

### Bitcoin by the Numbers — fresh CSV advertised, access blocked
- CDD observations advertised through 2026-11-25.
- CSV download is advertised; site retrieval remains HTTP 403 in our current route. CSV endpoint, licence, and payload not verified.

### GitHub BTC Direction ML dataset — historical only
- A public study lists a `cdd.csv` file and reports coverage through 2025-09-25. The documented data download was September 2025.
- This is a useful lead for an old historical cross-check, but it is not current/fresh. Provenance/licence of the exact CDD values should be checked before use.

## Status table

| Source | Freshness | Raw access | Method / provenance | Decision |
|---|---|---|---|---|
| OBM | Nov 24 | Accessible | Public full-history baseline, CC BY 4.0 | Keep baseline |
| BitcoinVero v2 | Sep 23 (partial) | URL published; current retrieval failed | Detailed method; limited validation, uncertified | Historical comparison only |
| Algoros | Daily, current page | JSON endpoint pattern; exact payload unresolved | Own node; no same-owner filtering | Investigate endpoint |
| ChainQuery | Current | Commercial bearer API | Own Core node, genesis backfill, method documented | Potential independent validation, access barrier |
| Bitcoin by the Numbers | Nov 25 advertised | CSV link, retrieval 403 | Method described; terms not verified | Candidate, blocked |
| OnChainLab | Oct 16 | JSON/CSV advertised | Own archive node; published full series | Stale |
| CoinGlass | Nov 28 | Access tier restricted | Provider metric; raw download not verified | Reference only |
| Newhedge | Recent | Token required | API; terms restrict use to research/non-commercial and disallow trading decision use | Not suitable for model use |
| BTC Direction ML GitHub | Sep 25 2025 | Public dataset listed | CDD file in study assets; provenance/licence review needed | Historical lead |

## Decision and next steps

- Do not replace OBM or splice sources.
- Do not change Research 10, Production, or notifications.
- Continue attempts to retrieve Algoros' actual JSON payload and Bitcoin by the Numbers CSV link; identify the exact endpoint/slug and test direct retrieval.
- For accessible data, first validate row coverage, date labels, missing/duplicate days, units, and method differences, then compare overlap against OBM and BitcoinVero.
- Keep the current CDD candidate hunt open. A chart value is not evidence of an auditable raw series.
