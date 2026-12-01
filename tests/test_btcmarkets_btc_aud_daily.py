import unittest
from datetime import date
from unittest.mock import Mock
from engines.research.btcmarkets_btc_aud_daily import fetch_candles, write_output

class FakeResponse:
    def __init__(self, payload): self.payload = payload
    def raise_for_status(self): pass
    def json(self): return self.payload

class BTCMarketsDailyTests(unittest.TestCase):
    def test_fetch_parses_and_sorts_rows(self):
        mock_get = Mock(return_value=FakeResponse([
            ["2026-01-02T00:00:00.000000Z", "110", "120", "100", "115", "5"],
            ["2026-01-01T00:00:00.000000Z", "100", "110", "90", "105", "4"],
        ]))
        rows = fetch_candles(date(2026,1,1), date(2026,1,2), get=mock_get)
        self.assertEqual([r["date"] for r in rows], ["2026-01-01", "2026-01-02"])
        self.assertEqual(rows[0]["close"], 105.0)
        self.assertEqual(mock_get.call_count, 1)
        self.assertEqual(mock_get.call_args.kwargs["params"]["timeWindow"], "1d")

    def test_missing_middle_day_rejected(self):
        mock_get = Mock(return_value=FakeResponse([
            ["2026-01-01T00:00:00Z", "1", "2", "1", "1.5", "1"],
            ["2026-01-03T00:00:00Z", "1", "2", "1", "1.5", "1"],
        ]))
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            fetch_candles(date(2026,1,1), date(2026,1,3), get=mock_get)

    def test_missing_requested_boundary_rejected(self):
        mock_get = Mock(return_value=FakeResponse([
            ["2026-01-02T00:00:00Z", "1", "2", "1", "1.5", "1"],
        ]))
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            fetch_candles(date(2026,1,1), date(2026,1,2), get=mock_get)

    def test_empty_response_rejected(self):
        with self.assertRaisesRegex(ValueError, "no candles"):
            fetch_candles(date(2026,1,1), date(2026,1,1), get=Mock(return_value=FakeResponse([])))

    def test_invalid_payload_rejected(self):
        with self.assertRaisesRegex(ValueError, "JSON array"):
            fetch_candles(date(2026,1,1), date(2026,1,1), get=Mock(return_value=FakeResponse({"ticks": []})))

    def test_provenance_sidecar_and_hash(self):
        import tempfile, json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "prices.csv"
            rows = [{"date":"2026-01-01","close":100.0,"open":99.0,"high":101.0,"low":98.0,"volume_btc":3.0}]
            meta = write_output(rows, p, date(2026,1,1), date(2026,1,1))
            self.assertEqual(meta["row_count"],1)
            self.assertTrue(meta["csv_sha256"])
            self.assertEqual(json.loads(p.with_suffix(".metadata.json").read_text())["source"],"BTC Markets public BTC-AUD market candles")

if __name__ == "__main__": unittest.main()
