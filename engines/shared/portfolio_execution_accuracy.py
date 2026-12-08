"""Read-only, currency-safe 2026 BTC portfolio entry accuracy.

The Portfolio screen stores ASX:IBIT as an estimated BTC-equivalent
economic exposure (not actual custody of BTC). Direct BTC records use
their actual entered quantity. This module never writes user data.

BTC/AUD reference: AUD cash paid including fees / BTC exposure.
BTC/USD reference: sum(AUD cash paid * USD-per-AUD FX at each trade date)
/ BTC exposure. Crucially: never compare AUD acquisition cost against
USD cycle low, nor use today's FX for historical trades.

Reference lows are manual, provisional and evaluated *with hindsight*;
they are NOT decision rules or independently verified cycle bottoms.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

START_2026 = pd.Timestamp("2026-01-01")
DEFAULT_REFERENCE_USD = 57_717.0
DEFAULT_REFERENCE_DATE = pd.Timestamp("2026-06-30")


def _positive_finite(value):
    try:
        v = float(value)
    except (ValueError, TypeError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _nonnegative_finite(value):
    try:
        v = float(value)
    except (ValueError, TypeError):
        return None
    return v if math.isfinite(v) and v >= 0 else None


def _day(value):
    if value is None or pd.isna(value):
        return None
    if isinstance(value, str):
        value = value.strip()
        for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
            try:
                d = pd.to_datetime(value, format=fmt, errors="raise")
                return d.tz_localize(None).normalize()
            except (TypeError, ValueError):
                continue
        return None
    try:
        d = pd.Timestamp(value)
        if pd.isna(d):
            return None
        if d.tz is not None:
            d = d.tz_convert("UTC").tz_localize(None)
        return d.normalize()
    except (ValueError, TypeError):
        return None


def _normalise_fx(usd_per_aud):
    if usd_per_aud is None:
        return pd.Series(dtype=float)
    fx = pd.Series(usd_per_aud, dtype="object").copy()
    fx.index = pd.to_datetime(fx.index, utc=True, errors="coerce")
    fx = fx[fx.index.notna()]
    fx.index = fx.index.tz_convert(None).normalize()
    fx = pd.to_numeric(fx, errors="coerce")
    fx = fx[np.isfinite(fx) & fx.gt(0)]
    return fx.sort_index().loc[lambda s: ~s.index.duplicated(keep="last")]


def fx_rate_asof(usd_per_aud, trade_date, *, max_lag_days=7):
    """Use *only* business-day rates published ON/BEFORE trade date."""
    rates = _normalise_fx(usd_per_aud)
    stamp = _day(trade_date)
    if stamp is None or rates.empty:
        return None
    eligible = rates.loc[rates.index <= stamp]
    if eligible.empty:
        return None
    ts = eligible.index[-1]
    if (stamp-ts).days > max_lag_days:
        return None
    return float(eligible.iloc[-1])


def calculate_portfolio_entry_error(
    rows,
    *,
    reference_price,
    reference_currency="USD",
    usd_per_aud=None,
    start_date=START_2026,
):
    """Calculate fee-inclusive weighted average acquisition price for 2026.

    Accepts the existing Streamlit *calculated* rows (BTC Equivalent populated),
    not the raw user ledger. Any dated positive-cash purchase missing BTC
    exposure or valid FX causes a clearly unavailable metric, rather than
    silently favouring only correctly priced transactions.
    """
    if reference_currency not in {"USD", "AUD"}:
        raise ValueError("Reference currency must be USD or AUD")
    ref=_positive_finite(reference_price)
    if ref is None:
        raise ValueError("Reference bottom price must be strictly positive")
    if not isinstance(rows, pd.DataFrame):
        raise TypeError("Portfolio rows must be a DataFrame")
    required={"Date", "AUD Spent", "Brokerage / Fee AUD", "BTC Equivalent"}
    if not required.issubset(rows.columns):
        raise ValueError("Missing required calculated portfolio columns")

    start=_day(start_date)
    if start is None:
        raise ValueError("Invalid start date")

    total_aud=0.0
    total_usd=0.0
    btc=0.0
    purchased_rows=0
    skipped_earlier=0
    issues=[]
    rates=_normalise_fx(usd_per_aud)
    row_errors=[None]*len(rows)
    for n, (_,row) in enumerate(rows.iterrows(),start=1):
        spent=_nonnegative_finite(row["AUD Spent"])
        fee=_nonnegative_finite(row["Brokerage / Fee AUD"])
        quantity=_positive_finite(row["BTC Equivalent"])
        trade_date=_day(row.get("_purchase_date",row["Date"]))
        if spent is None or fee is None:
            issues.append(f"Row {n}: invalid AUD amount or brokerage.")
            continue
        if spent==0 and (quantity is None or quantity==0):
            continue
        # Do not count old synthetic-history purchases in real 2026 portfolio.
        if trade_date is None:
            issues.append(f"Row {n}: missing or invalid purchase date.")
            continue
        if trade_date < start:
            skipped_earlier+=1
            continue
        if spent <= 0 or quantity is None:
            issues.append(f"Row {n}: missing AUD consideration or BTC-equivalent quantity.")
            continue
        cash=spent+fee
        total_aud+=cash
        btc+=quantity
        purchased_rows+=1
        reference_cash=cash
        if reference_currency=="USD":
            fx=fx_rate_asof(rates,trade_date)
            if fx is None:
                issues.append(f"Row {n}: USD/AUD FX unavailable on or before {trade_date.date()}.")
                continue
            reference_cash=cash*fx
            total_usd+=reference_cash
        row_errors[n-1]=100*(reference_cash/quantity/ref-1)

    # No misleading partial result if some purchase costs or FX were missing.
    average_aud=total_aud/btc if btc>0 and not issues else None
    average_reference=(
        (total_usd/btc if reference_currency=="USD" else average_aud)
        if btc>0 and not issues else None
    )
    error_pct=(100*(average_reference/ref-1)
               if average_reference is not None else None)
    return {
        "since":str(start.date()),
        "reference_currency":reference_currency,
        "reference_bottom":ref,
        "purchase_rows":purchased_rows,
        "excluded_pre2026_rows":skipped_earlier,
        "btc_equivalent":btc,
        "aud_paid_including_fees":total_aud,
        "weighted_average_aud":average_aud,
        "weighted_average_in_reference_currency":average_reference,
        "error_pct":error_pct,
        "per_transaction_error_pct":row_errors,
        "within_25pct": (abs(error_pct)<=25 if error_pct is not None else None),
        "issues":issues,
        "provisional_reference":True,
        "measure":"BTC-equivalent weighted acquisition-price error; buys only.",
    }


def latest_observed_cycle_bottom(btc_history, usd_per_aud, *, start_date="2024-04-20"):
    """Return the lowest observed post-peak daily BTC/AUD close and same-day USD price.

    Mirrors Cycle Trading's definition without importing its dashboard dependency
    tree. Uses historical daily BTC/USD closes and dated USD-per-AUD FX, never
    future FX. Missing/stale observations fail closed.
    """
    if not isinstance(btc_history, pd.DataFrame) or btc_history.empty:
        raise ValueError("BTC daily price history unavailable")
    if "price" not in btc_history.columns:
        raise ValueError("BTC daily history is missing its price column")

    prices = pd.to_numeric(btc_history["price"], errors="coerce").dropna().copy()
    prices.index = pd.to_datetime(prices.index, utc=True, errors="coerce")
    prices = prices[prices.index.notna()]
    prices.index = prices.index.normalize()
    prices = prices[~prices.index.duplicated(keep="last")].sort_index()
    start = pd.Timestamp(start_date, tz="UTC")
    prices = prices.loc[start:]
    if len(prices) < 2:
        raise ValueError("Insufficient observed BTC price history since the halving")

    rates = _normalise_fx(usd_per_aud)
    if rates.empty:
        raise ValueError("Historical USD/AUD rates unavailable")
    # Cycle Trading accepts only an FX observation no more than five calendar
    # days old for each BTC close.
    rates.index = pd.to_datetime(rates.index, utc=True).normalize()
    aligned = rates.reindex(prices.index, method="ffill")
    fx_dates = pd.Series(rates.index, index=rates.index).reindex(
        prices.index, method="ffill"
    )
    if aligned.isna().any() or fx_dates.isna().any():
        raise ValueError("Missing historical USD/AUD before cycle BTC price")
    lag = (prices.index.to_series(index=prices.index) - fx_dates).dt.days
    if lag.gt(5).any() or lag.lt(0).any():
        raise ValueError("Stale or future USD/AUD rates in cycle observations")

    # USD-per-AUD is inverted to obtain AUD per USD, as in Cycle Trading.
    aud_prices = prices.mul(aligned.rdiv(1.0))
    if aud_prices.isna().any() or not (aud_prices > 0).all():
        raise ValueError("Invalid calculated historical BTC/AUD closes")
    peak_date = aud_prices.idxmax()
    post_peak = aud_prices.loc[peak_date:]
    if len(post_peak) < 2:
        raise ValueError("No recorded period after observed cycle peak")
    bottom_date = post_peak.idxmin()
    bottom_aud = float(post_peak.loc[bottom_date])
    if bottom_aud >= float(aud_prices.loc[peak_date]):
        raise ValueError("No lower observed trough after the cycle peak")

    bottom_usd = float(prices.loc[bottom_date])
    if not (math.isfinite(bottom_usd) and bottom_usd > 0 and
            math.isfinite(bottom_aud) and bottom_aud > 0):
        raise ValueError("Invalid observed cycle-bottom price")
    return {
        "date": bottom_date.date().isoformat(),
        "price_usd": bottom_usd,
        "price_aud": bottom_aud,
        "asof_date": prices.index[-1].date().isoformat(),
        "source": "Daily BTC/USD closes × same-date-or-prior Frankfurter USD→AUD rate",
        "record_count": len(aud_prices),
    }
