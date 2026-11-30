# CDD Freshness Candidate Audit — Algoros (30 Nov 2026)

**Scope:** Public-source research only. No code/data, composite calculation, Production, or notifications changed.

## Candidate: Algoros raw CDD

- Public metric page: https://algoros.ai/metrics/cdd/
- The page reports **daily CDD from its own Bitcoin full node**, updated after each completed UTC day and after six confirmations, usually within hours.
- Method description: sum BTC amount × age in days of spent outputs, based on creation/spend block timestamps. It states that it does not filter transfers between wallets of the same owner.
- The page says its history begins in **2011**, so it is not yet verified as full genesis coverage for rebuilding cumulative Value Days Destroyed / Terminal Price from the start.
- Its methodology page states chart series are published as JSON at **`/data/<slug>.json`**. The likely CDD path is `https://algoros.ai/data/cdd.json`, but direct machine retrieval was not verified in this audit (the browser fetch was inaccessible). This is an unverified endpoint, not a confirmed data feed.
- The public page shows a current reading but does not expose a dated raw CSV in the accessible page text. Freshness is strong; reproducible historical retrieval and complete early history are not established.

## Decision

**Candidate for further retrieval testing only; do not replace OBM.** Algoros appears to be a promising fresh, independent own-node CDD observation source. Before integration, obtain a machine-readable series and verify:
1. exact downloadable endpoint, access and licence;
2. history coverage (including whether 2009–2011 is absent);
3. daily date conventions, timestamp-age policy and zero/missing-day handling;
4. common-date parity against OBM and BitcoinVero;
5. cumulative VDD / Terminal Price impact if any early-history gap exists.

## Related fresh-source cross-checks

- CoinGlass raw CDD: public page observed through **28 Nov 2026**, 23,051,344.6504 BTC-days; full-history point count stated as 6,539 since 2009-01-03. Machine-readable full-history route still not verified.
- CoinGlass entity-adjusted CDD: observed through **27 Nov 2026**, 26,088,777.8079 BTC-days. This is a different metric and is not raw CDD parity.
- ChainQuery: public research page describes an independent full-chain scan and own-node CDD method, but daily historical export access remains unverified.
- BitcoinVero v2.0.0: tagged full-history dataset is verified accessible, but ends 23 Sep 2026 (partial last UTC date), so it remains a static independent parity benchmark rather than a fresh feed.

## Summary

Freshness candidates are improving, but the requirement is still **fresh + reproducible full-history data + method parity**. OBM remains the baseline. No candidate should be spliced into the cumulative series or used to recalculate the Research 10 score until the validation protocol is completed.
