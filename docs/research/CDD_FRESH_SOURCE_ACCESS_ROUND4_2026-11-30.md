# CDD Fresh Source Access Round 4 — 30 Nov 2026

**Research-only:** no code, CDD values, Research 10 score, Production signal, datasets, or notifications changed.

## Algoros endpoint test

The methodology page says metric data is JSON at `/data/<slug>.json`, daily rebuild after UTC close, and rejects builds older than three days. CDD page states own-node data, daily resolution, history from 2011, six-confirmation finality, and no same-owner transfer filtering.

Tested direct endpoint URLs using our available retrieval:
- `https://algoros.ai/data/cdd.json` — inaccessible through retrieval environment (internal/unavailable result)
- `https://algoros.ai/data/oc_btc_bdd.json` — inaccessible through retrieval environment

The exact CDD slug remains unconfirmed. These failures are access-path failures; they do not establish that the files are absent.

## Bitcoin by the Numbers endpoint test

CDD page reports data through 2026-11-25 and advertises a CSV. Direct retrieval of the page returned HTTP 403. Exact CSV endpoint and downloadable bytes remain unverified.

## New observation: OBM age-band CDD data

The Open Bitcoin Metrics repository documents:
- `obm_cdd_btcxdays_daily`: raw daily CDD (BTC-days)
- `obm_cdd_age_band_btcxdays_daily`: CDD decomposition by spent-output age band
- `obm_cdd_per_supply_days_daily`: supply-normalized derived series

These are valuable research extensions of the existing OBM dataset but do not represent a fresh independent CDD source. Keep OBM as baseline; age-band CDD may be considered for research features later, with proper scope and validation.

## Current decision

No raw fresh candidate successfully downloaded. No data import, parity test, metric update, or strategy change. Continue focusing on public CSV/JSON payloads and independent sources. Do not attempt to substitute chart values or splice series.
