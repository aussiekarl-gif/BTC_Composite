# CDD Candidate Access Check — CryptoKeyhole — 30 Nov 2026

**Research-only:** no metric data, code, Research 10, Production or notifications changed.

## Candidate
CryptoKeyhole's Bitcoin chart "Coin Days Destroyed by Long- and Short-Term Holders" documents daily total CDD split into coins younger than 155 days and older coins, with 14-day LTH dominance. Method states it uses locally operated validated Bitcoin Core data, header timestamps, BTC-days, no entity adjustment, and does not filter self-transfers/change.

Chart:
https://cryptokeyhole.com/charts/btc/?metric=ckh.Raw155dCohortCDD

## Access result
- Chart page explicitly states the displayed sample is 2019–2022 and latest readings/full history are included with Pro.
- CryptoKeyhole API documentation says keyless no-signup access applies to Free charts only; all chart identifiers are accessible in API according to plan access.
- The chart's CDD cohort metric is therefore not confirmed as free. We should not attempt to treat the sample graph as full-history raw data.
- API's documented series interface supports timestamps, exact decimal text, finality, source clocks, coverage, revision, method and quality metadata for accessible metrics. This is technically attractive but the relevant CDD metric access is plan-restricted.
- Free charts are licensed CC BY 4.0, but this does not establish the license/access status for a Pro-only metric.

## Decision
Strong methodology candidate, but not an accessible free raw CDD source. Keep as access-restricted reference only. No import, parity test or Research 10 change.
