"""Bounded Frankfurter retry tests for the paper-only Cycle forward collector."""
from unittest.mock import patch
import unittest

import pandas as pd
import requests

from engines.research import cycle_forward_public_series as source


class FakeResponse:
    def __init__(self, status_code, payload=None):
        self.status_code = status_code
        self._payload = payload or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(
                f"HTTP {self.status_code}", response=self
            )


def price_payload():
    return {
        "values": [
            {"x": int(pd.Timestamp("2026-12-09T00:00:00Z").timestamp()), "y": 47253.44},
            {"x": int(pd.Timestamp("2026-12-10T00:00:00Z").timestamp()), "y": 46866.60},
        ]
    }


def fx_payload():
    return {
        "rates": {
            "2026-12-09": {"AUD": 1.5172},
            "2026-12-10": {"AUD": 1.5180},
        }
    }


class CycleForwardPublicSeriesRetryTests(unittest.TestCase):
    def test_transient_522_then_success_preserves_the_same_source_dates(self):
        responses = [
            FakeResponse(200, price_payload()),
            FakeResponse(522),
            FakeResponse(200, fx_payload()),
        ]
        with patch.object(source.requests, "get", side_effect=responses) as get, \
             patch.object(source.time, "sleep") as sleep:
            price, fx = source.fetch_public_series_with_retry(asof="2026-12-11")

        self.assertEqual(get.call_count, 3)
        self.assertEqual(sleep.call_count, 1)
        self.assertEqual(str(price.index[-1].date()), "2026-12-10")
        self.assertEqual(str(fx.index[-1].date()), "2026-12-10")
        self.assertAlmostEqual(float(fx.iloc[-1, 0]), 1.5180)

    def test_persistent_522_fails_after_three_bounded_attempts(self):
        responses = [
            FakeResponse(200, price_payload()),
            FakeResponse(522),
            FakeResponse(522),
            FakeResponse(522),
        ]
        with patch.object(source.requests, "get", side_effect=responses) as get, \
             patch.object(source.time, "sleep") as sleep:
            with self.assertRaises(requests.HTTPError):
                source.fetch_public_series_with_retry(asof="2026-12-11")

        self.assertEqual(get.call_count, 4)  # one BTC request + three FX attempts
        self.assertEqual(sleep.call_count, 2)

    def test_non_transient_client_error_is_not_retried(self):
        responses = [FakeResponse(200, price_payload()), FakeResponse(400)]
        with patch.object(source.requests, "get", side_effect=responses) as get, \
             patch.object(source.time, "sleep") as sleep:
            with self.assertRaises(requests.HTTPError):
                source.fetch_public_series_with_retry(asof="2026-12-11")

        self.assertEqual(get.call_count, 2)
        sleep.assert_not_called()

    def test_connection_timeout_is_retried_once_then_success(self):
        responses = [
            FakeResponse(200, price_payload()),
            requests.Timeout("temporary timeout"),
            FakeResponse(200, fx_payload()),
        ]
        with patch.object(source.requests, "get", side_effect=responses) as get, \
             patch.object(source.time, "sleep") as sleep:
            price, fx = source.fetch_public_series_with_retry(asof="2026-12-11")

        self.assertEqual(get.call_count, 3)
        self.assertEqual(sleep.call_count, 1)
        self.assertEqual(str(price.index[-1].date()), "2026-12-10")
        self.assertEqual(str(fx.index[-1].date()), "2026-12-10")


    def test_success_path_matches_shared_bridge_exactly(self):
        from engines.research import verified_recent_price_bridge as shared

        with patch.object(source.requests, "get", side_effect=[
            FakeResponse(200, price_payload()),
            FakeResponse(200, fx_payload()),
        ]):
            actual_price, actual_fx = source.fetch_public_series_with_retry(
                asof="2026-12-11"
            )
        with patch.object(shared.requests, "get", side_effect=[
            FakeResponse(200, price_payload()),
            FakeResponse(200, fx_payload()),
        ]):
            expected_price, expected_fx = shared.fetch_public_series(
                asof="2026-12-11"
            )

        pd.testing.assert_frame_equal(actual_price, expected_price)
        pd.testing.assert_frame_equal(actual_fx, expected_fx)


if __name__ == "__main__":
    unittest.main()
