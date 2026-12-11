"""Research-only BTC/FX fetch for the prospective Cycle tape.

This is deliberately separate from the shared Cycle/Streamlit price bridge.
It preserves the same Blockchain.com and Frankfurter inputs and date rules,
but retries transient Frankfurter HTTP/network failures a small, bounded
number of times. It never falls back to another provider or changes a price.
"""
from __future__ import annotations

import time

import pandas as pd
import requests

from engines.research.verified_recent_price_bridge import (
    FX_ENDPOINT,
    PRICE_ENDPOINT,
    SOURCE_DATE,
    parse_blockchain_price,
    parse_frankfurter_fx,
)

USER_AGENT = "BTC-Composite-Research-Audit/1.0"
RETRYABLE_HTTP_STATUS = frozenset({408, 425, 429, 500, 502, 503, 504, 522, 524})
FX_MAX_ATTEMPTS = 3
FX_RETRY_BACKOFF_SECONDS = 1.0


def _get_frankfurter_with_retry(url: str, *, params: dict, timeout: int = 30):
    """Retry only transient transport/server failures; fail closed otherwise."""
    headers = {"User-Agent": USER_AGENT}
    for attempt in range(FX_MAX_ATTEMPTS):
        try:
            response = requests.get(
                url, params=params, headers=headers, timeout=timeout
            )
        except (requests.Timeout, requests.ConnectionError):
            if attempt + 1 >= FX_MAX_ATTEMPTS:
                raise
            time.sleep(FX_RETRY_BACKOFF_SECONDS * (2 ** attempt))
            continue

        if (
            response.status_code in RETRYABLE_HTTP_STATUS
            and attempt + 1 < FX_MAX_ATTEMPTS
        ):
            time.sleep(FX_RETRY_BACKOFF_SECONDS * (2 ** attempt))
            continue

        response.raise_for_status()
        return response

    raise RuntimeError("Frankfurter retry loop exhausted without a response")


def fetch_public_series_with_retry(*, asof, timeout: int = 30):
    """Return the same dated public BTC/USD and USD/AUD series as the shared bridge.

    Blockchain.com is requested once. Frankfurter receives up to three
    attempts for transient 408/425/429/5xx/522/524 or connection/timeout
    failures. A persistent failure still raises; no alternate FX provider,
    stale fixing, future fixing, or backfill is introduced.
    """
    end = pd.Timestamp(asof)
    if end.tzinfo is None:
        end = end.tz_localize("UTC")
    else:
        end = end.tz_convert("UTC")
    end = end.normalize()
    now = pd.Timestamp.now(tz="UTC").normalize()
    if end > now:
        raise ValueError("Do not fetch future observations")

    headers = {"User-Agent": USER_AGENT}
    price_response = requests.get(
        PRICE_ENDPOINT,
        params={"timespan": "all", "format": "json", "sampled": "false"},
        headers=headers,
        timeout=timeout,
    )
    price_response.raise_for_status()
    price = parse_blockchain_price(price_response.json())

    fx_url = FX_ENDPOINT + f"{SOURCE_DATE}..{end.strftime('%Y-%m-%d')}"
    fx_response = _get_frankfurter_with_retry(
        fx_url, params={"from": "USD", "to": "AUD"}, timeout=timeout
    )
    fx = parse_frankfurter_fx(fx_response.json())
    return price, fx
