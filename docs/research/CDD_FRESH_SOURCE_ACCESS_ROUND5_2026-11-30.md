# CDD Fresh Source Access Round 5 — 30 Nov 2026

**Research-only:** no code, CDD data, Research 10, Production signal, notifications, or strategy changes.

## AskTheTape — export policy/access clarified
- Page displays a fresh daily CDD metric (23,400,786 on Nov 28, 2026) and advertises whole-history export.
- Method has a 0.01 BTC minimum-output threshold, own node extension since July 2026, prior archive reconstruction, and a documented recent node/archive seam. A daily judging report records 76 birth×spend cells differing on 18 of 378 closed days for the native-node segment, which is not yet vouched until explained.
- Site homepage says chart data is free to view, but files and API key are available on the Tape plan; it also states personal viewing, no scraping or redistribution.
- Therefore, whole-history export is advertised but access is paid and terms prohibit scraping/redistribution. Not suitable as a free raw-data candidate. Chart display remains comparison-only; note the homepage and metric page displayed different dates/values at access time, reinforcing the need to validate dated series rather than headline values.

## SatoshiBench — not a CDD history source
- Site describes a full-node-backed API and snapshots JSON under `/snapshots/*.json`.
- Snapshot index currently reports unavailable; nightly snapshot infrastructure exists, but CDD metric is only a live sparkline/last-24-block drilldown in the current catalogue.
- No daily full-history CDD export was verified. Do not treat this as a CDD dataset candidate yet.

## OBM — age-band series as a research feature
OBM publicly documents raw daily CDD and CDD decomposed by spent-output age band, plus supply-normalized CDD. These series are existing baseline/derived extensions, not a fresh independent source. The age-band decomposition may be useful for a separate research experiment later, but this round makes no feature or score changes.

## Decision
No fresh raw CDD series was successfully acquired. Keep OBM as baseline. Do not replace, splice, update scores, or change Production/notifications. Continue searching for direct public CSV/JSON datasets with explicit method and licence.
