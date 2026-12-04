"""Shared portfolio purchase editor and calculated-transactions table.

Production and Research deliberately share this UI implementation. Strategy
signals, risk calculations and model state remain owned by their respective apps.
BTC/USD is a live spot display reference captured on save; it is never a trade fill.
"""
from __future__ import annotations
import datetime as dt
import json
import urllib.error
import urllib.request
import numpy as np
import pandas as pd


def parse_portfolio_date(value):
    """Parse supported portfolio dates into a Python date, or None."""
    if pd.isna(value):
        return None
    text = str(value).strip()
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y-%m-%d"):
        try:
            return dt.datetime.strptime(text, fmt).date()
        except (TypeError, ValueError):
            continue
    parsed = pd.to_datetime(text, dayfirst=True, errors="coerce")
    return parsed.date() if pd.notna(parsed) else None


def add_btc_usd_reference(portfolio_df, fetch_btc_history, today=None):
    """Return a display copy with purchase-date BTC/USD references."""
    today = today or dt.date.today()
    display = portfolio_df.copy()
    display["BTC Price (USD)"] = pd.Series(np.nan, index=display.index, dtype=float)
    if display.empty or "Date" not in display.columns:
        return display

    purchase_dates = display["Date"].map(parse_portfolio_date)
    valid_dates = [d for d in purchase_dates if d is not None and d <= today]
    if not valid_dates:
        return display
    try:
        history = fetch_btc_history(min(valid_dates) - dt.timedelta(days=7), max(valid_dates))
        if history is None or history.empty or "price" not in history.columns:
            return display
        dated = history[["price"]].copy()
        dated.index = pd.to_datetime(dated.index, utc=True).tz_convert(None).normalize()
        daily_usd = (
            pd.to_numeric(dated["price"], errors="coerce")
            .groupby(level=0).last().dropna().sort_index()
        )
        for idx, purchase_date in purchase_dates.items():
            if purchase_date is None or purchase_date > today:
                continue
            prior = daily_usd.loc[:pd.Timestamp(purchase_date)]
            if not prior.empty:
                display.at[idx, "BTC Price (USD)"] = float(prior.iloc[-1])
    except Exception:
        # Optional reference data must never block access to the actual ledger.
        pass
    return display



def fetch_live_btc_usd_quote(*, timeout=12, now=None):
    """Fetch a fresh BTC/USD spot quote, trying independent public providers.

    The quote is a display reference captured at request time, not a trade fill.
    Provider failures are isolated; no historical close or cached quote is used
    as a substitute for a failed live request.
    """
    captured_at = now or dt.datetime.now(dt.timezone.utc)
    if captured_at.tzinfo is None:
        captured_at = captured_at.replace(tzinfo=dt.timezone.utc)
    captured_at = captured_at.astimezone(dt.timezone.utc)

    providers = (
        (
            "CoinGecko",
            "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd",
            lambda payload: payload.get("bitcoin", {}).get("usd"),
        ),
        (
            "Coinbase",
            "https://api.coinbase.com/v2/prices/BTC-USD/spot",
            lambda payload: payload.get("data", {}).get("amount"),
        ),
        (
            "Kraken",
            "https://api.kraken.com/0/public/Ticker?pair=XBTUSD",
            lambda payload: next(iter(payload.get("result", {}).values()))["c"][0],
        ),
    )
    for provider, url, extract_price in providers:
        try:
            request = urllib.request.Request(
                url,
                headers={"User-Agent": "BTC-Composite-portfolio-reference/1.0"},
            )
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            price = float(extract_price(payload))
            if np.isfinite(price) and price > 0:
                return {
                    "price_usd": price,
                    "captured_at_utc": captured_at.isoformat(),
                    "provider": f"{provider} spot API",
                }
        except Exception:
            # Try the next independent live provider. Never use historical data.
            continue
    return None


def apply_live_btc_usd_quote(portfolio_df, quote):
    """Apply one captured live BTC/USD quote uniformly to every transaction row."""
    display = portfolio_df.copy()
    price = quote.get("price_usd") if isinstance(quote, dict) else None
    try:
        price = float(price)
    except (TypeError, ValueError):
        price = np.nan
    if not np.isfinite(price) or price <= 0:
        price = np.nan
    if np.isfinite(price) and price > 0:
        display["BTC Price (USD)"] = price
        display["BTC USD Quote Time UTC"] = str(quote.get("captured_at_utc", ""))
    else:
        # Legacy portfolio rows may contain 0.0 placeholders. Never render
        # those as a real quote; preserve only previously saved positive quotes.
        if "BTC Price (USD)" not in display.columns:
            display["BTC Price (USD)"] = np.nan
        else:
            existing = pd.to_numeric(display["BTC Price (USD)"], errors="coerce")
            display["BTC Price (USD)"] = existing.where(existing > 0, np.nan)
        if "BTC USD Quote Time UTC" not in display.columns:
            display["BTC USD Quote Time UTC"] = ""
        else:
            invalid = pd.to_numeric(display["BTC Price (USD)"], errors="coerce").isna()
            # Replace the whole column rather than masked-assigning into a
            # persisted extension/categorical dtype. This is robust across
            # pandas versions and affects only the display copy.
            timestamps = display["BTC USD Quote Time UTC"].astype(object).tolist()
            invalid_rows = invalid.tolist()
            display["BTC USD Quote Time UTC"] = [
                "" if is_invalid else timestamp
                for timestamp, is_invalid in zip(timestamps, invalid_rows)
            ]
    return display

def render_purchase_editor(st, portfolio_df, portfolio_cols):
    """Render the one shared editable Purchases table."""
    st.subheader("Purchases")
    st.caption(
        "For ASX:IBIT enter the purchase date as DD/MM/YY, units bought and total AUD trade value. "
        "Brokerage defaults to A$3. The app automatically looks up BTC/AUD for the purchase date "
        "and calculates BTC-equivalent exposure. For Direct BTC, enter the actual BTC received."
    )
    if portfolio_df.empty:
        portfolio_df = pd.DataFrame([
            {"Date":"19/06/26","Asset":"ASX:IBIT","AUD Spent":1700.0,"Brokerage / Fee AUD":3.0,"Units / BTC Received":100.0,"BTC AUD Price":0.0},
            {"Date":"26/08/26","Asset":"ASX:IBIT","AUD Spent":2092.0,"Brokerage / Fee AUD":3.0,"Units / BTC Received":100.0,"BTC AUD Price":0.0},
            {"Date":"31/08/26","Asset":"ASX:IBIT","AUD Spent":2061.0,"Brokerage / Fee AUD":3.0,"Units / BTC Received":100.0,"BTC AUD Price":0.0},
            {"Date":"01/09/26","Asset":"ASX:IBIT","AUD Spent":2087.0,"Brokerage / Fee AUD":3.0,"Units / BTC Received":100.0,"BTC AUD Price":0.0},
            {"Date":"02/09/26","Asset":"ASX:IBIT","AUD Spent":2050.0,"Brokerage / Fee AUD":3.0,"Units / BTC Received":100.0,"BTC AUD Price":0.0},
        ])
        for col in portfolio_cols:
            if col not in portfolio_df.columns:
                portfolio_df[col] = np.nan if col == "BTC Price (USD)" else ""
        st.session_state["portfolio_live_rows"] = portfolio_df.to_dict(orient="records")

    editor_df = portfolio_df.copy()
    if "BTC Price (USD)" not in editor_df.columns:
        editor_df["BTC Price (USD)"] = np.nan
    if "BTC USD Quote Time UTC" not in editor_df.columns:
        editor_df["BTC USD Quote Time UTC"] = ""
    with st.form("portfolio_edit_form", clear_on_submit=False):
        starting_capital = st.number_input(
            "Starting Deployment Capital (AUD)", min_value=0.0,
            value=float(st.session_state["portfolio_live_starting_capital"]),
            step=10000.0, format="%.2f", key="portfolio_starting_capital_form",
        )
        edited = st.data_editor(
            editor_df, num_rows="dynamic", width="stretch", hide_index=True,
            column_config={
                "Date": st.column_config.TextColumn("Date (DD/MM/YY)", help="Australian date format, e.g. 02/09/26"),
                "Asset": st.column_config.SelectboxColumn("Asset", options=["ASX:IBIT","Direct BTC"], required=True),
                "AUD Spent": st.column_config.NumberColumn("AUD Spent", min_value=0.0, format="A$%.2f"),
                "Brokerage / Fee AUD": st.column_config.NumberColumn("Brokerage / Fee AUD", min_value=0.0, default=3.0, format="A$%.2f"),
                "Units / BTC Received": st.column_config.NumberColumn("Units / BTC Received", min_value=0.0, format="%.8f"),
                "BTC Price (USD)": st.column_config.NumberColumn(
                    "BTC Price (USD)", format="US$%.2f", disabled=True,
                    help="One live BTC/USD spot quote captured when Save Portfolio Changes was pressed; not an executed trade price.",
                ),
                "BTC USD Quote Time UTC": st.column_config.TextColumn(
                    "BTC/USD Quote Time (UTC)", disabled=True,
                ),
            },
            column_order=["Date","Asset","AUD Spent","Brokerage / Fee AUD","Units / BTC Received","BTC Price (USD)","BTC USD Quote Time UTC"],
            key="portfolio_editor_form",
        )
        submitted = st.form_submit_button("Save Portfolio Changes", type="primary", use_container_width=True)
    if submitted:
        st.session_state["portfolio_live_rows"] = edited[portfolio_cols].to_dict(orient="records")
        st.session_state["portfolio_live_starting_capital"] = float(starting_capital)
        st.session_state["portfolio_starting_capital"] = float(starting_capital)
        st.session_state["portfolio_save_pending"] = True
    else:
        edited = pd.DataFrame(st.session_state["portfolio_live_rows"])
        for col in portfolio_cols:
            if col not in edited.columns:
                edited[col] = "" if col in ("Date","Asset") else 0.0
        edited = edited[portfolio_cols]
        starting_capital = float(st.session_state["portfolio_live_starting_capital"])
    return edited, starting_capital, submitted


def render_calculated_transactions(st, clean, portfolio_accuracy, btc_usd_quote=None):
    """Render the one shared read-only Calculated Transactions table."""
    clean = clean.copy()
    clean["Date"] = clean["_purchase_date"].apply(lambda x: x.strftime("%d/%m/%y") if pd.notna(x) else "")
    clean["Entry Error vs Bottom %"] = portfolio_accuracy["per_transaction_error_pct"]
    columns = [
        "Date","Asset","AUD Spent","Brokerage / Fee AUD","Units / BTC Received",
        "ETF Unit Price AUD","BTC AUD Price","BTC Price (USD)","BTC Eq / ETF Unit",
        "BTC Equivalent","Entry Error vs Bottom %",
    ]
    config = {
        "AUD Spent": st.column_config.NumberColumn(format="dollar"),
        "Brokerage / Fee AUD": st.column_config.NumberColumn(format="dollar"),
        "Units / BTC Received": st.column_config.NumberColumn(format="%.8g"),
        "ETF Unit Price AUD": st.column_config.NumberColumn(format="dollar"),
        "BTC AUD Price": st.column_config.NumberColumn(format="dollar"),
        "BTC Price (USD)": st.column_config.NumberColumn(format="US$%.2f", help="Historical BTC/USD daily reference on or before purchase date; not an ETF execution price."),
        "BTC Eq / ETF Unit": st.column_config.NumberColumn(format="%.4f"),
        "BTC Equivalent": st.column_config.NumberColumn(format="%.4f"),
        "Entry Error vs Bottom %": st.column_config.NumberColumn(
            "Entry Error vs Bottom (%)", format="%.2f%%",
            help="Fee-inclusive purchase price error relative to the editable provisional bottom, in the selected currency.",
        ),
    }
    st.subheader("Calculated Transactions")
    st.dataframe(clean[columns], width="stretch", hide_index=True, column_config=config)
    st.caption(
        "For ASX:IBIT, the app calculates the ETF unit price from AUD spent ÷ units, automatically "
        "looks up BTC/AUD for the purchase date, then estimates BTC-equivalent exposure as AUD trade "
        "value ÷ BTC/AUD. This is an economic exposure estimate, not the exact bitcoin legally held "
        "for each ETF unit."
    )
    if btc_usd_quote and btc_usd_quote.get("captured_at_utc"):
        st.caption(
            f"BTC/USD spot reference: {btc_usd_quote['provider']} · captured "
            f"{btc_usd_quote['captured_at_utc']} · same quote applied to every row. "
            "This is not the historical BTC price on each transaction date."
        )
    else:
        st.caption("BTC/USD spot reference unavailable. No historical price has been substituted.")
    return clean
