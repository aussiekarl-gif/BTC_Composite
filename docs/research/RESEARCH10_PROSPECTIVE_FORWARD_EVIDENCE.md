# Research10 Prospective Forward Evidence

This branch stores immutable daily score observations for Research10. It is a prospective research record, not a trading system.

## What is captured
- Complete six-component score and component risk values.
- Score date, source dates, snapshot generation timestamp, capture timestamp.
- Method and equal-weight definition.
- Code SHA and signal SHA-256.
- First observed score for a given date; revisions for an already captured date fail rather than overwrite.

## Safety / scope
- Research-only branch: `research/research10-forward-ledger`.
- No Production model changes, portfolio transactions, automated orders, or ntfy.
- The tape is idempotent; duplicate schedule runs for one score date do not duplicate records.
- Freshness guard rejects stale snapshots (36h) and score dates older than two days.
- Future outcome fields are explicitly not recorded yet. BTC/AUD benchmark and 30/90/180/365-day grading will be a separate follow-up after capture reliability is demonstrated; no future results are fabricated.

## Interpretation
Daily records are prospective observations of score values as first captured, not provider-vintage certified raw data. Historical source revisions may affect reconstructed backtests, but cannot rewrite this tape.
