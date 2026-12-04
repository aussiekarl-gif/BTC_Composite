from __future__ import annotations

import datetime as dt
import unittest
from unittest.mock import patch
import io
import urllib.error
from pathlib import Path

import pandas as pd

from engines.shared.portfolio_buy_tables import (
    add_btc_usd_reference,
    apply_live_btc_usd_quote,
    parse_portfolio_date,
)


ROOT = Path(__file__).resolve().parents[1]


class SharedPortfolioBuyTablesTests(unittest.TestCase):
    def test_both_apps_use_the_same_purchase_and_calculated_table_renderers(self):
        for relative in (
            "engines/production/production_app.py",
            "engines/research/research_app.py",
        ):
            source = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("render_purchase_editor(", source)
            self.assertIn("render_calculated_transactions(", source)
            self.assertIn("fetch_live_btc_usd_quote(", source)
            self.assertIn("apply_live_btc_usd_quote(", source)
            self.assertNotIn("add_btc_usd_reference(", source)
            self.assertNotIn('st.subheader("Purchases")', source)
            self.assertNotIn('st.subheader("Calculated Transactions")', source)

    def test_date_parser_accepts_australian_and_iso_dates(self):
        self.assertEqual(parse_portfolio_date("16/11/26"), dt.date(2026, 11, 16))
        self.assertEqual(parse_portfolio_date("2026-11-16"), dt.date(2026, 11, 16))
        self.assertIsNone(parse_portfolio_date("not a date"))

    def test_btc_usd_is_same_date_or_previous_observation_only(self):
        today = dt.date(2026, 11, 16)
        frame = pd.DataFrame({
            "Date": ["14/11/26", "15/11/26", "16/11/26", "17/11/26"],
            "Asset": ["ASX:IBIT"] * 4,
        })
        history = pd.DataFrame(
            {"price": [100_000.0, 101_000.0]},
            index=pd.to_datetime(["2026-11-14", "2026-11-16"], utc=True),
        )
        calls = []
        def fetch(start, end):
            calls.append((start, end))
            return history

        result = add_btc_usd_reference(frame, fetch, today=today)
        self.assertEqual(result["BTC Price (USD)"].tolist()[:3],
                         [100_000.0, 100_000.0, 101_000.0])
        self.assertTrue(pd.isna(result.loc[3, "BTC Price (USD)"]))
        self.assertEqual(len(calls), 1)

    def test_live_quote_is_applied_identically_to_every_row(self):
        frame = pd.DataFrame({
            "Date": ["09/11/26", "16/11/26", "03/12/26"],
            "AUD Spent": [10348.0, 9124.01, 10083.0],
        })
        quote = {
            "price_usd": 68432.15,
            "captured_at_utc": "2026-12-03T01:00:00+00:00",
            "provider": "CoinGecko spot API",
        }
        result = apply_live_btc_usd_quote(frame, quote)
        self.assertEqual(result["BTC Price (USD)"].tolist(), [68432.15] * 3)
        self.assertEqual(frame.columns.tolist(), ["Date", "AUD Spent"])

    def test_missing_live_quote_does_not_fall_back_to_historical_price(self):
        frame = pd.DataFrame({"Date": ["16/11/26"]})
        result = apply_live_btc_usd_quote(frame, None)
        self.assertTrue(pd.isna(result.loc[0, "BTC Price (USD)"]))

    def test_existing_saved_quote_is_preserved_without_a_new_capture(self):
        frame = pd.DataFrame({
            "Date": ["16/11/26"],
            "BTC Price (USD)": [68432.15],
            "BTC USD Quote Time UTC": ["2026-12-03T01:00:00+00:00"],
        })
        result = apply_live_btc_usd_quote(frame, None)
        self.assertEqual(result.loc[0, "BTC Price (USD)"], 68432.15)
        self.assertEqual(result.loc[0, "BTC USD Quote Time UTC"], "2026-12-03T01:00:00+00:00")

    def test_reference_lookup_does_not_mutate_authoritative_rows(self):
        frame = pd.DataFrame({"Date": ["16/11/26"], "AUD Spent": [1234.0]})
        history = pd.DataFrame(
            {"price": [101_000.0]},
            index=pd.to_datetime(["2026-11-16"], utc=True),
        )
        result = add_btc_usd_reference(frame, lambda *_: history,
                                       today=dt.date(2026, 11, 16))
        self.assertNotIn("BTC Price (USD)", frame.columns)
        self.assertEqual(frame.loc[0, "AUD Spent"], 1234.0)
        self.assertEqual(result.loc[0, "BTC Price (USD)"], 101_000.0)



    def test_zero_quote_clears_categorical_timestamp_without_dtype_error(self):
        frame = pd.DataFrame({
            "Date": ["01/09/26", "02/09/26"],
            "BTC Price (USD)": [0.0, 68432.15],
            "BTC USD Quote Time UTC": pd.Categorical([
                "old timestamp", "valid timestamp"
            ]),
        })
        result = apply_live_btc_usd_quote(frame, None)
        self.assertTrue(pd.isna(result.loc[0, "BTC Price (USD)"]))
        self.assertEqual(result.loc[0, "BTC USD Quote Time UTC"], "")
        self.assertEqual(result.loc[1, "BTC USD Quote Time UTC"], "valid timestamp")

    def test_zero_quote_clears_string_extension_timestamp_without_dtype_error(self):
        frame = pd.DataFrame({
            "Date": ["01/09/26", "02/09/26"],
            "BTC Price (USD)": [0.0, 68432.15],
            "BTC USD Quote Time UTC": pd.Series(
                ["old timestamp", "valid timestamp"], dtype="string"
            ),
        })
        result = apply_live_btc_usd_quote(frame, None)
        self.assertTrue(pd.isna(result.loc[0, "BTC Price (USD)"]))
        self.assertEqual(result.loc[0, "BTC USD Quote Time UTC"], "")
        self.assertEqual(result.loc[1, "BTC USD Quote Time UTC"], "valid timestamp")

    def test_legacy_zero_usd_placeholders_are_displayed_as_missing(self):
        frame = pd.DataFrame({
            "Date": ["01/09/26", "02/09/26"],
            "BTC Price (USD)": [0.0, float("nan")],
            "BTC USD Quote Time UTC": ["", ""],
        })
        result = apply_live_btc_usd_quote(frame, None)
        self.assertTrue(pd.isna(result.loc[0, "BTC Price (USD)"]))
        self.assertTrue(pd.isna(result.loc[1, "BTC Price (USD)"]))


    def test_live_quote_falls_back_to_coinbase_when_coingecko_fails(self):
        class Response:
            def __init__(self, payload):
                self.payload = payload
            def __enter__(self):
                return self
            def __exit__(self, *args):
                return False
            def read(self):
                return self.payload

        responses = [
            urllib.error.HTTPError("url", 429, "rate limited", {}, None),
            Response(b'{"data":{"amount":"91234.56"}}'),
        ]
        with patch(
            "engines.shared.portfolio_buy_tables.urllib.request.urlopen",
            side_effect=responses,
        ):
            from engines.shared.portfolio_buy_tables import fetch_live_btc_usd_quote
            quote = fetch_live_btc_usd_quote(
                now=dt.datetime(2026, 12, 4, 7, 0, tzinfo=dt.timezone.utc)
            )
        self.assertEqual(quote["price_usd"], 91234.56)
        self.assertEqual(quote["provider"], "Coinbase spot API")
        self.assertEqual(quote["captured_at_utc"], "2026-12-04T07:00:00+00:00")

    def test_live_quote_returns_none_when_all_providers_fail(self):
        with patch(
            "engines.shared.portfolio_buy_tables.urllib.request.urlopen",
            side_effect=urllib.error.URLError("network unavailable"),
        ):
            from engines.shared.portfolio_buy_tables import fetch_live_btc_usd_quote
            self.assertIsNone(fetch_live_btc_usd_quote())

if __name__ == "__main__":
    unittest.main()
