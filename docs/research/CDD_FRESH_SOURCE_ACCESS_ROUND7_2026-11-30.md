# CDD Fresh Source Access Round 7 — 30 Nov 2026

**Research-only:** no metric data, model, Research 10, Production, dashboard, or notification changes.

## Public research-repository search
A GitHub code search across CDD / coin-days-destroyed / CSV phrases did not locate a credible independent full-history daily raw CDD dataset. Search results were largely unrelated or provider clients, not data payloads. No repository was promoted as a candidate without actual data evidence.

## Fresh public display with downloadable CSV advertised: Bitcoin by the Numbers
- Page says daily CDD through 2026-11-25 and advertises a CSV download.
- Method shown: sum spent output BTC amount × days since last movement.
- Retrieval page is still HTTP 403 in this environment. CSV link/endpoint and payload remain unverified.
- A promising fresh display only, not a source acquisition.

## Blocklytics
- Public API docs describe `GET https://api.blocklytics.net/api/public/v1/cdd`, daily/block windows and date range filters.
- API requires an x-api-key. No anonymous payload verified. Keep as gated candidate.

## Newhedge API
- Requires a 24-character token. Daily CDD endpoint is documented, with whole daily series default, timestamps, units and optional definition.
- Terms restrict API/data to informational, research and non-commercial use and disclaim use for trading/investment/decision-making. That makes it unsuitable for our intended strategy validation. Do not integrate.

## ChainQuery
- Current page reports full-chain scan and describes CDD by input spend time minus previous-output time, amount-weighted.
- Raw endpoint/API access is not verified as public/free. Do not treat a displayed chart as data acquisition.

## Decision
No fresh, independent, accessible raw CDD series acquired. Keep OBM baseline. Do not use gated/terms-incompatible providers. Bitcoin by the Numbers remains an access lead only. Continue searching for a free, license-compatible, retrievable data file or consider independently reconstructing CDD from a verifiable blockchain source, with the latter treated as a separate feasibility study and not undertaken automatically.
