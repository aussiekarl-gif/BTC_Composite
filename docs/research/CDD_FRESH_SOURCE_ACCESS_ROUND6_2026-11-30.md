# CDD Fresh Source Access Round 6 — 30 Nov 2026

**Research-only:** no model, data, score, Production, dashboard, or notification changes.

## Newly verified direct routes

### OnChainLab
The CDD page's source links resolve to:
- JSON: `https://onchainlab.net/data/series/cdd.json`
- full daily CSV: `https://onchainlab.net/data/all_metrics.csv`

The page claims a cryptographically committed archive and own-node reconstruction, but the series is stale at 2026-10-16 (6,236 rows, starting 2009-01-12). Direct link resolution is verified, but the response payload could not be retrieved and inspected in this runtime. Treat as a documented public route, not an acquired/validated dataset. It is not a fresh replacement yet.

### OBM raw CDD CSV
GitHub Contents API confirms a directly downloadable, licensed dataset file:
`metrics/obm_cdd_btcxdays_daily/obm_cdd_btcxdays_daily.csv`
Raw URL:
`https://raw.githubusercontent.com/diegorllanos/open-bitcoin-metrics/main/metrics/obm_cdd_btcxdays_daily/obm_cdd_btcxdays_daily.csv`
Repository documentation confirms CC BY 4.0 data licensing and full-node/indexer-derived methodology. This is our baseline source—not an independent replacement. The CSV's current contents were not retrieved in this environment.

### Bitcoin by the Numbers
Search-indexed page advertises CDD data through 2026-11-25 and a CSV download. The page itself remains blocked (403) in the retrieval environment, so neither endpoint nor payload was verified. Retain as a promising fresh candidate, pending actual access.

## Access limitation
This execution runtime cannot resolve external DNS for direct Python/container downloads. GitHub connector can inspect repo metadata/text, but cannot fetch the external CSV payload in a validated form here. Avoid claiming data acquisition or validation.

## Decision
No fresh independent raw series acquired. OBM remains baseline; OnChainLab is a stale documented candidate; Bitcoin by the Numbers remains inaccessible. Continue only if we can retrieve and inspect the actual dataset payload or identify a source with reliable raw access.
