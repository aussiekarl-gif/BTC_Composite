# BTC Markets BTC/AUD daily price candidate

Research-only collector for native BTC-AUD daily exchange candles. The provider endpoint and method are documented, but live availability and the historical coverage must be established by the public-data smoke run before adopting the source in the Research10 outcome grader.

- Source: BTC Markets public market-candles API, market `BTC-AUD`
- Endpoint: `https://api.btcmarkets.net/v3/markets/BTC-AUD/candles`
- Interval: daily candles (`timeWindow=1d`), UTC day
- Output: CSV with date, close, OHLC and volume plus a JSON provenance sidecar with retrieval timestamp, requested range, row count, SHA-256 and method version
- Collector requests bounded windows (up to 999 days) and validates the payload, positive closes, duplicate dates and gaps. It does not interpolate.
- Limitations: exchange-specific price, not a global composite; provider historical revisions cannot be ruled out. Preserve the daily raw captures and their hashes if used for prospective evidence.

Run:
```bash
python -m engines.research.btcmarkets_btc_aud_daily --start 2017-01-01 --end 2026-12-01 --output artifacts/btcmarkets_btc_aud_daily.csv
```

**Adoption gate:** Do not schedule Research10 grading against this feed until the diagnostic smoke workflow succeeds and its observed coverage, dates, and endpoint behavior have been reviewed.
