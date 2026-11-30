# CDD Fresh Source Access Follow-up — 30 Nov 2026

**Research-only:** no code, metric, Research 10 score, Production signal, dataset, or notifications changed.

## Newhedge API

- CDD has a documented endpoint: `GET https://newhedge.io/api/v2/metrics/coin-days-destroyed/coin_days_destroyed?api_token=YOUR_TOKEN`.
- Daily `1d` resolution is supported; the documentation states 00:00 UTC day labels. API requests require a 24-character token.
- Pro token history is described as rolling 365 days; Advanced/Enterprise have longer/full access. This means it is not a free full-history raw replacement, and API token access is plan-dependent.
- Usage terms state research/non-commercial use only and disclaim suitability for trading/investment decisions.
- Newhedge chart download controls are advertised (CSV/XLS/JSON), but direct export access was not verified. Do not assume free bulk-history access from the chart UI.

## OnChainLab

- The CDD chart's download link confirms a direct JSON route: `https://onchainlab.net/data/series/cdd.json`.
- Its published series currently has 6,236 observations from 2009-01-12 through **2026-10-16**. This route is machine-readable in principle, but it is currently stale and does not solve freshness.
- The full daily CSV link points to `https://onchainlab.net/data/all_metrics.csv`; the available retrieval environment rejected CSV content-type, so payload was not inspected.

## Bitcoin by the Numbers

- CDD page reports observations through **2026-11-25** and advertises a CSV download.
- Site retrieval returned 403, so the exact CSV route, access policy, contents, and license were not verified.

## Decision

No source passes the full requirement (fresh + accessible raw historical file + transparent method + usable terms + parity). Keep OBM as baseline. Fresh candidates remain external validation targets; do not splice them into OBM or recalculate Research 10.