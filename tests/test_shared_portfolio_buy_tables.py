from __future__ import annotations

import datetime as dt
import unittest
from pathlib import Path

import pandas as pd

from engines.shared.portfolio_buy_tables import add_btc_usd_reference, parse_portfolio_date

ROOT = Path(__file__).resolve().parents[1]


class SharedPortfolioBuyTablesTests(unittest.TestCase):
    def test_both_apps_use_historical_purchase_date_lookup(self):
        for relative in (
            "engines/production/production_app.py",
            "engines/research/research_app.py",
        ):
            source = (ROOT / relative).read_text(encoding="utf-8")
            self.assertIn("add_btc_usd_reference(", source)
            self.assertIn("render_purchase_editor(", source)
            self.assertIn("render_calculated_transactions(", source)
            self.assertNotIn("fetch_live_btc_usd_quote(", source)
            self.assertNotIn("apply_live_btc_usd_quote(", source)

    def test_date_parser_accepts_australian_and_iso_dates(self):
        self.assertEqual(parse_portfolio_date("16/11/26"), dt.date(2026, 11, 16))
        self.assertEqual(parse_portfolio_date("2026-11-16"), dt.date(2026, 11, 16))
        self.assertIsNone(parse_portfolio_date("not a date"))

    def test_each_row_gets_its_own_historical_price(self):
        today = dt.date(2026, 12, 4)
        frame = pd.DataFrame({
            "Date": ["26/05/26", "08/09/26", "14/09/26", "15/09/26"],
            "Asset": ["ASX:IBIT"] * 4,
            "AUD Spent": [2040.76, 20883.0, 19893.0, 10912.5],
        })
        history = pd.DataFrame(
            {"price": [50194.0, 62000.0, 63500.0]},
            index=pd.to_datetime(["2026-05-26", "2026-09-08", "2026-09-14"], utc=True),
        )
        calls = []
        def fetch(start, end):
            calls.append((start, end))
            return history

        result = add_btc_usd_reference(frame, fetch, today=today)
        self.assertEqual(
            result["BTC Price (USD)"].tolist(),
            [50194.0, 62000.0, 63500.0, 63500.0],
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(frame["AUD Spent"].tolist(), [2040.76, 20883.0, 19893.0, 10912.5])

    def test_future_or_invalid_dates_are_not_filled(self):
        frame = pd.DataFrame({"Date": ["05/12/26", "not a date"]})
        history = pd.DataFrame(
            {"price": [90000.0]},
            index=pd.to_datetime(["2026-12-04"], utc=True),
        )
        result = add_btc_usd_reference(
            frame, lambda *_: history, today=dt.date(2026, 12, 4)
        )
        self.assertTrue(result["BTC Price (USD)"].isna().all())

    def test_missing_history_leaves_price_blank(self):
        frame = pd.DataFrame({"Date": ["26/05/26"]})
        result = add_btc_usd_reference(frame, lambda *_: None, today=dt.date(2026, 12, 4))
        self.assertTrue(pd.isna(result.loc[0, "BTC Price (USD)"]))


if __name__ == "__main__":
    unittest.main()
