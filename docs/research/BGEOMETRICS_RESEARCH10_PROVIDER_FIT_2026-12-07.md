# BGeometrics / Bitcoin Data API — Research10 Provider Fit Review

**Review date:** 2026-12-07  
**Scope:** Research10 daily-source freshness only. No model, score, dataset, Production path, portfolio data, or notification changes.

## Executive finding

Do not route Research10 through the existing `BGEOMETRICS_TOKEN` integration as a freshness fix. The credential is already read by the legacy V5.9 research and Production model modules, but that integration currently requests only:

- `mvrv-zscore`
- `fear-greed`
- `regime-score`

It does not supply the six Research10 inputs as a validated bundle. Research10's daily refresh is separately implemented in `.github/workflows/cowen_onchain_daily_refresh.yml` and currently acquires Explore21, Coin Metrics Community, Aethereal, Open Bitcoin Metrics, and the validated Algoros CDD extension.

The existing BGeometrics endpoint helper uses `https://bitcoin-data.com/v1`, sends `Authorization: Bearer <token>`, and caches responses for one hour. The helper's current three-endpoint bundle is for the legacy DCA engine, not Research10.

## Fit against Research10 inputs

| Research10 input | BGeometrics coverage found | Assessment |
|---|---|---|
| Puell Multiple | Daily `/v1/puell-multiple` listed in the Free Plan documentation | Possible cross-check; not an automatic improvement over the current Explore21 source without freshness and formula parity testing |
| MVRV | MVRV endpoint/metric is advertised; the changelog says the most recent seven days may be delayed on Free | Not a dependable latest-data fix on Free |
| MVRV Z-Score | MVRV Z-Score is advertised; recent-data access restrictions apply to the MVRV family | Not a dependable latest-data fix on Free |
| Transaction Fees | Block API lists per-block `fee-sats` / `fee-usd`; no validated daily total-fees-in-BTC endpoint was established in this review | Not a drop-in replacement for the Aethereal/Coin Metrics daily fees series |
| Terminal Price | Daily `/v1/terminal-price` is listed on the API status page | Potential cross-check only; free history is limited to four years and current formula/series parity has not been tested |
| mCTC | No matching, method-documented Research10 mCTC series was identified in the public endpoint material reviewed | No replacement established |

The public Free Plan page documents a four-year history limit and 15 requests/day. Research10 uses a prior-only percentile with a 1,825-observation window (five years) and requires at least 365 prior observations. Four years is therefore insufficient to reproduce the intended full five-year rolling reference history. A shorter provider history must not be silently treated as equivalent.

The public status page listed CDD and Terminal Price as operational, while the displayed latest observations were around five days old. The status page itself showed its most recent 72-hour response-time record dated 2026-12-02, so this is not evidence of a live freshness guarantee. Operational status is not the same as a current daily observation.

## Credential findings

- `BGEOMETRICS_TOKEN` is referenced by the legacy Research and Production modules and is passed as a Bearer token.
- A repository code search found no reference to `BITCOIN_DATA_API_TOKEN`. It is therefore not a separately integrated credential name in the current code.
- Repository code cannot establish whether either secret is configured in GitHub Actions or Streamlit Cloud, and secret values were not inspected.
- Do not create a second secret or duplicate the same credential under another name unless the provider or deployment configuration demonstrates a distinct credential is required.

## Decision

1. Keep the existing Research10 source workflow unchanged.
2. Do not increase polling frequency or add BGeometrics to the six-input composite.
3. Do not replace OBM/Algoros CDD history with the BGeometrics four-year feed.
4. Do not substitute per-block fee data for daily total fees without a defined aggregation boundary and parity validation.
5. Treat BGeometrics as a possible separately labelled cross-check only. Any future trial must capture actual endpoint payloads, latest observation dates, units, history depth, missing dates, and formula/method metadata before any adoption decision.
6. Keep Production and Research10 scoring, inputs, weights, and notifications unchanged.

## Sources checked

- BGeometrics API overview: https://bitcoin-data.com/
- Free Plan endpoint list and limits: https://bitcoin-data.com/bguser/free-features.html
- API changelog, including recent MVRV-family delay behaviour: https://bitcoin-data.com/bguser/changelog
- API system status: https://portal.bitcoin-data.com/system-status.html
- Premium Block API fee endpoint descriptions: https://bitcoin-data.com/bguser/premium-features.html
- Existing code: `engines/research/research_model.py`
- Research10 refresh: `.github/workflows/cowen_onchain_daily_refresh.yml`
- Research10 calculation: `engines/research/research10_daily_snapshot.py`

**Conclusion:** Existing BGeometrics access is not a solution to the present Research10 freshness bottleneck. The limiting factor remains publication/completeness of the current validated source series, not the absence of another API token.
