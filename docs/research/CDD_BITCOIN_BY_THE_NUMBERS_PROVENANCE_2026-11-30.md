# CDD Data Source Provenance — Bitcoin by the Numbers (30 Nov 2026)

## Confirmed source and acquisition

The repository file `data/cdd.csv` was manually downloaded by the repository owner from the Bitcoin by the Numbers Coin Days Destroyed page:

- Page: https://bitcoinbythenumbers.com/metrics/cdd/
- Repository file: `data/cdd.csv`
- Current format: CSV, columns `date` and `Coin Days Destroyed`
- File's first observed date: 2010-08-17
- File's latest observed date: 2026-11-25
- The file was uploaded directly to the repository on 2026-11-30 (commit `d06aec21badc80b26009480ed4c855495bb83e3b`).

The source identity and manual acquisition were confirmed by the repository owner. This supersedes the earlier research notes that described the advertised Bitcoin by the Numbers CSV as inaccessible and unverified as an acquisition: the website remained inaccessible to our retrieval environment, but the owner successfully downloaded the data manually.

## Validation status — NOT YET VALIDATED

The file is a promising fresh candidate but is not approved as a Research 10 input yet. Pending checks:

1. Audit complete date sequence, missing dates, duplicate dates, blank/invalid/negative values, and row count.
2. Obtain/record provider methodology, units, treatment of coinbase outputs, intra-day/timezone boundaries, and any filters.
3. Compare overlapping values against Open Bitcoin Metrics (OBM) and BitcoinVero v2; report absolute and relative differences, correlation, and cumulative totals. Correlation alone is not sufficient.
4. Review large observations and possible outliers; distinguish valid whale activity from data errors.
5. Check license/permission for research use and redistribution of the CSV in this repository.
6. Record reproducible acquisition details (download date, page, file hash) and establish a controlled refresh procedure.

## Decision

- Keep OBM as the validated baseline for the Research 10 metric until the checks above are complete.
- Treat `data/cdd.csv` as an unvalidated fresh candidate.
- No CDD metric, score, dashboard, Research 10, Production, or notification behavior is changed by this provenance record.
- Do not automatically merge or splice the candidate series into the baseline.
