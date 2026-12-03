#!/usr/bin/env python3
"""Streamlit UI for V5.9 Research. Calculation/data logic lives in research_model.py."""
from pathlib import Path as _Path
import sys as _sys

_REPO_ROOT = _Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in _sys.path:
    _sys.path.insert(0, str(_REPO_ROOT))

from engines.chart_interaction import apply_chart_crosshair
from engines.research import research_model as _model
from engines.research.v59_risk_display import display_research_risk, display_research_risk_series
from engines.shared.dca_purchase_status import dca_purchase_display
from engines.research.v59_risk_visibility import (
    aggressive_candidate_preview, highlighted_histogram_bucket,
)
from engines.research.v59_live_signal_snapshot import snapshot_from_scored
from engines.research.v59_aggressive_manual_plan import (
    manual_ibit_plan, broker_fields_fingerprint,
)
from engines.shared.portfolio_store import load_portfolio, save_portfolio
from engines.shared.ibit_dca_display import show_ibit_dca_equivalent
from engines.shared.btc_ibit_comparison import show_btc_ibit_comparison
from engines.shared.model_settings_store import (
    load_dca_target_date,save_dca_target_date,choose_target_date,
)
from engines.shared.portfolio_transactions import merge_legacy_purchase_editor,portfolio_positions
from engines.shared.broker_portfolio_snapshot import (
    snapshot_as_portfolio_positions, render_broker_snapshot_editor, merge_broker_snapshot,
)
from engines.shared.portfolio_buy_tables import (
    fetch_live_btc_usd_quote, apply_live_btc_usd_quote, parse_portfolio_date, render_purchase_editor, render_calculated_transactions,
)
from engines.shared.risk_ladder_chart import risk_ladder_chart_labels
from engines.shared.portfolio_execution_accuracy import (
    calculate_portfolio_entry_error, DEFAULT_REFERENCE_USD, DEFAULT_REFERENCE_DATE,
)
from engines.research.cycle_backtest import (
    simulate_buy_and_hold_benchmark,
    simulate_cycle_strategy,
    simulate_next_observation_strategy,
    walk_forward_parameter_sweep,
)

# Preserve the historical UI namespace so the unchanged Streamlit UI behaves
# exactly as before, including helpers whose names begin with an underscore.
globals().update({k: v for k, v in vars(_model).items() if not k.startswith("__")})

# ================================================================
# Streamlit UI
# ================================================================



# Unified dashboard theme shared by V5.8.2 and V5.9 (UI only).
st.markdown("""
<style>
:root { --btc-bg:#071521; --btc-panel:#0a2133; --btc-border:#174c6b; --btc-blue:#13a8ff; --btc-green:#16e6a1; --btc-text:#f5f9fc; }
.stApp { background: radial-gradient(circle at 50% -15%, #0b2a3e 0%, #071521 40%, #06111b 100%); color:var(--btc-text); }
/* NAS/local Streamlit chrome: keep the dashboard dark edge-to-edge. UI only. */
[data-testid="stHeader"] { background:transparent!important; height:0!important; min-height:0!important; }
[data-testid="stToolbar"], [data-testid="stDecoration"], #MainMenu, footer { display:none!important; visibility:hidden!important; }
[data-testid="stAppViewContainer"] { background:transparent!important; }
[data-testid="stMain"] { background:transparent!important; }
.block-container { max-width:1500px; padding-top:.65rem; padding-bottom:3rem; }
h1,h2,h3,h4 { color:#f5f9fc!important; letter-spacing:-.02em; }
p,label,.stCaption { color:#dce8f0; }
[data-testid="stSidebar"] { background:#06131f; border-right:1px solid #123c57; }
[data-testid="stSidebar"] [role="radiogroup"] > label { background:#0a2133; border:1px solid #174c6b; border-radius:10px; padding:.35rem .55rem; margin:.18rem 0; }
[data-testid="stMetric"] { background:linear-gradient(180deg,#0b2638,#081d2d); border:1px solid #174c6b; border-radius:12px; padding:14px 16px; min-height:104px; box-shadow:0 6px 20px rgba(0,0,0,.16); }
[data-testid="stMetricLabel"] { color:#c9dce8; font-weight:700; }
[data-testid="stMetricValue"] { color:#f7fbff; font-weight:800; }
[data-testid="stExpander"] { background:#081d2d; border:1px solid #174c6b; border-radius:12px; overflow:hidden; margin:.45rem 0; }
[data-testid="stExpander"] summary { background:#0a2435; font-weight:700; }
[data-testid="stForm"] { background:#081d2d; border:1px solid #174c6b; border-radius:14px; padding:1rem; }
.stButton > button,.stDownloadButton > button,[data-testid="stFormSubmitButton"] button { border-radius:9px; border:1px solid #168fd0; background:linear-gradient(180deg,#129eea,#0879bd); color:white; font-weight:800; }
[data-baseweb="input"] > div,[data-baseweb="select"] > div,[data-baseweb="base-input"] { background:#091c2a!important; border-color:#174c6b!important; }
[data-testid="stDataFrame"],[data-testid="stTable"] { border:1px solid #174c6b; border-radius:10px; overflow:hidden; }
[data-testid="stAlert"] { border-radius:10px; border:1px solid #1d6085; }
hr { border-color:#174c6b!important; }
/* Robust local/NAS Streamlit header removal across old/new DOM variants. */
header[data-testid="stHeader"], [data-testid="stHeader"], .stAppHeader, [data-testid="stAppHeader"] { display:none!important; visibility:hidden!important; height:0!important; min-height:0!important; background:#071521!important; }
.stAppToolbar, [data-testid="stToolbar"], [data-testid="stAppToolbar"], [data-testid="stDecoration"], #MainMenu { display:none!important; visibility:hidden!important; height:0!important; }
[data-testid="stMainBlockContainer"], [data-testid="stAppViewBlockContainer"], .block-container { padding-top:.45rem!important; margin-top:0!important; }
header, [class*="stAppHeader"] { background:#071521!important; }

[data-testid="stPlotlyChart"],[data-testid="stVegaLiteChart"] { background:#081d2d; border:1px solid #174c6b; border-radius:12px; padding:.35rem; }

/* DS220+ local Streamlit: remove reserved top shell, not just toolbar contents. */
:root, html, body, #root {
    --header-height: 0rem !important;
    background: #071521 !important;
    margin: 0 !important;
    padding: 0 !important;
}
#root, #root > div, .stApp, [data-testid="stAppViewContainer"] {
    background: #071521 !important;
    margin-top: 0 !important;
    padding-top: 0 !important;
    top: 0 !important;
}
header[data-testid="stHeader"], [data-testid="stHeader"], .stAppHeader,
[data-testid="stAppHeader"], .stAppToolbar, [data-testid="stToolbar"],
[data-testid="stAppToolbar"], [data-testid="stDecoration"], #MainMenu {
    display: none !important;
    visibility: hidden !important;
    position: absolute !important;
    top: 0 !important;
    height: 0 !important;
    min-height: 0 !important;
    max-height: 0 !important;
    margin: 0 !important;
    padding: 0 !important;
    border: 0 !important;
}
/* Streamlit 1.50+ can reserve the header height on the main element even when the header is hidden. */
.stMain, [data-testid="stMain"], main, section.main {
    background: #071521 !important;
    margin-top: 0 !important;
    padding-top: 0 !important;
    top: 0 !important;
}
[data-testid="stMainBlockContainer"], [data-testid="stAppViewBlockContainer"],
.main .block-container, .block-container {
    margin-top: 0 !important;
    padding-top: 0.35rem !important;
}
/* Catch any anonymous shell immediately above the main content. */
[data-testid="stAppViewContainer"] > div,
[data-testid="stAppViewContainer"] > section {
    background-color: #071521 !important;
}

/* ---------------------------------------------------------
   My Portfolio — force Streamlit input surfaces to dark theme
   --------------------------------------------------------- */
[data-baseweb="input"],
[data-baseweb="input"] > div,
[data-baseweb="base-input"],
[data-baseweb="base-input"] > div,
[data-baseweb="select"] > div {
    background-color: #071521 !important;
    color: #f5f9fc !important;
    border-color: #174c6b !important;
}
[data-baseweb="input"] input,
[data-baseweb="base-input"] input {
    background-color: #071521 !important;
    color: #f5f9fc !important;
    -webkit-text-fill-color: #f5f9fc !important;
}
[data-testid="stNumberInput"] button {
    background-color: #071521 !important;
    color: #f5f9fc !important;
    border-color: #174c6b !important;
}
[data-testid="stFileUploader"] section,
[data-testid="stFileUploader"] section > div {
    background-color: #071521 !important;
    color: #f5f9fc !important;
    border-color: #174c6b !important;
}
[data-testid="stFileUploader"] button {
    background-color: #0a2133 !important;
    color: #f5f9fc !important;
    border: 1px solid #174c6b !important;
}
[data-testid="stDataFrame"],
[data-testid="stDataEditor"],
[data-testid="stDataFrame"] > div,
[data-testid="stDataEditor"] > div {
    background-color: #071521 !important;
    border-color: #174c6b !important;
}
[data-testid="stDataFrame"] canvas,
[data-testid="stDataEditor"] canvas {
    background-color: #071521 !important;
}
div[role="listbox"],
ul[role="listbox"],
div[role="option"] {
    background-color: #071521 !important;
    color: #f5f9fc !important;
}
div[role="option"]:hover {
    background-color: #0a2133 !important;
}

</style>
""", unsafe_allow_html=True)

# Browser-local persistence: survives normal app reruns/redeploys on the same browser/device.
# CSV export remains available as a portable backup.
PERSISTENCE_KEY = "btc_dynamic_dca_v59_research_state"
SHARED_PORTFOLIO_KEY = "btc_dynamic_dca_shared_portfolio_v1"
browser_state = {}
local_storage = None

def _parse_saved_date(value, fallback):
    try:
        parsed = pd.to_datetime(value, errors="coerce")
        if pd.notna(parsed):
            return parsed.date()
    except Exception:
        pass
    return fallback

def _load_browser_state():
    if not LOCAL_STORAGE_AVAILABLE:
        return {}
    try:
        store = LocalStorage()
        raw = store.getItem(PERSISTENCE_KEY)
        if isinstance(raw, str) and raw.strip():
            data = json.loads(raw)
            return data if isinstance(data, dict) else {}
        if isinstance(raw, dict):
            return raw
    except Exception:
        return {}
    return {}

def _save_browser_state(state):
    if not LOCAL_STORAGE_AVAILABLE:
        return
    try:
        store = LocalStorage()
        store.setItem(PERSISTENCE_KEY, json.dumps(state, default=str))
    except Exception:
        pass


def _multiplier_curve_controls(default_curve, storage_key):
    """Render a safe, browser-persistent custom multiplier curve."""
    defaults = [(float(risk), float(mult)) for risk, mult in default_curve]
    saved = browser_state.get(storage_key, {}) if isinstance(browser_state, dict) else {}
    saved_points = saved.get("points", []) if isinstance(saved, dict) else []
    saved_by_risk = {}
    for point in saved_points if isinstance(saved_points, list) else []:
        try:
            saved_by_risk[round(float(point[0]), 6)] = float(point[1])
        except (TypeError, ValueError, IndexError):
            continue

    with st.expander("Advanced Multiplier Settings", expanded=False):
        st.caption(
            "Custom settings affect V5.9 only. Multipliers must stay level or decrease as risk rises."
        )
        reset = st.button("Restore model defaults", key=f"{storage_key}_restore")
        if reset:
            st.session_state.pop(f"{storage_key}_enabled", None)
            for risk, _ in defaults:
                st.session_state.pop(f"{storage_key}_{risk:.2f}", None)
            saved = {"enabled": False, "points": []}
            saved_by_risk = {}
        enabled = st.toggle(
            "Use custom multiplier curve",
            value=bool(saved.get("enabled", False)),
            key=f"{storage_key}_enabled",
        )

        curve = []
        for risk, default_mult in defaults:
            initial = default_mult if reset else saved_by_risk.get(round(risk, 6), default_mult)
            mult = st.number_input(
                f"Risk {risk:.2f}",
                min_value=0.0,
                max_value=16.0,
                value=float(initial),
                step=0.05,
                format="%.2f",
                key=f"{storage_key}_{risk:.2f}",
                disabled=not enabled,
            )
            curve.append((risk, float(mult)))

        valid = all(curve[i][1] >= curve[i + 1][1] for i in range(len(curve) - 1))
        if enabled and not valid:
            st.error("Custom curve not applied: multipliers cannot increase as risk rises.")
        elif enabled:
            st.success("Custom curve active")
        else:
            st.caption("Model default curve active")

    active_curve = curve if enabled and valid else defaults
    browser_state[storage_key] = {
        "enabled": bool(enabled),
        "points": [[risk, mult] for risk, mult in curve],
    }
    _save_browser_state(browser_state)
    return active_curve, bool(enabled and valid)


def _load_shared_portfolio(fallback_state=None):
    """Load portfolio data shared by V5.8.2 and V5.9 on this browser/device.

    On first use, V5.8.2 is the preferred migration source so an existing production
    portfolio automatically appears in V5.9 even if V5.9 is opened first.
    """
    fallback_state = fallback_state if isinstance(fallback_state, dict) else {}
    fallback = fallback_state.get("portfolio", {}) if isinstance(fallback_state.get("portfolio", {}), dict) else {}
    if not LOCAL_STORAGE_AVAILABLE:
        return fallback.copy()
    try:
        store = LocalStorage()
        raw = store.getItem(SHARED_PORTFOLIO_KEY)
        if isinstance(raw, str) and raw.strip():
            data = json.loads(raw)
            if isinstance(data, dict):
                return data
        elif isinstance(raw, dict):
            return raw

        # One-time migration. Prefer the existing V5.8.2 production portfolio.
        migration_candidates = []
        for legacy_key in ("btc_dynamic_dca_v58_state", "btc_dynamic_dca_v59_research_state"):
            legacy_raw = store.getItem(legacy_key)
            legacy_state = None
            if isinstance(legacy_raw, str) and legacy_raw.strip():
                try:
                    legacy_state = json.loads(legacy_raw)
                except Exception:
                    legacy_state = None
            elif isinstance(legacy_raw, dict):
                legacy_state = legacy_raw
            if isinstance(legacy_state, dict) and isinstance(legacy_state.get("portfolio"), dict):
                migration_candidates.append(legacy_state["portfolio"])
        if fallback:
            migration_candidates.append(fallback)

        for candidate in migration_candidates:
            if candidate:
                store.setItem(SHARED_PORTFOLIO_KEY, json.dumps(candidate, default=str))
                return candidate.copy()
    except Exception:
        pass
    return fallback.copy()


def _save_shared_portfolio(portfolio):
    """Persist only portfolio inputs in a cross-version shared namespace."""
    if not LOCAL_STORAGE_AVAILABLE or not isinstance(portfolio, dict):
        return
    try:
        store = LocalStorage()
        store.setItem(SHARED_PORTFOLIO_KEY, json.dumps(portfolio, default=str))
    except Exception:
        pass

browser_state = _load_browser_state()
browser_portfolio = _load_shared_portfolio(browser_state)
server_portfolio, portfolio_storage_error = load_portfolio()
shared_portfolio = server_portfolio if server_portfolio.get("rows") else browser_portfolio
if server_portfolio.get("broker_snapshot"):
    shared_portfolio = dict(shared_portfolio) if isinstance(shared_portfolio, dict) else {}
    shared_portfolio["broker_snapshot"] = server_portfolio["broker_snapshot"]
# DCA Today may use only the authoritative durable portfolio. Browser snapshots
# remain available to My Portfolio recovery, but never authorise a cash recommendation.
verified_portfolio_positions = None
portfolio_verified = False
broker_snapshot_error = None
broker_snapshot_ledger_warning = None
portfolio_ledger_error = None
if not portfolio_storage_error and isinstance(server_portfolio, dict):
    _broker_snapshot = server_portfolio.get("broker_snapshot")
    if _broker_snapshot:
        try:
            verified_portfolio_positions = snapshot_as_portfolio_positions(_broker_snapshot)
            portfolio_verified = True
            _ledger_candidate = server_portfolio
            if not _ledger_candidate.get("rows") and isinstance(browser_portfolio, dict):
                _ledger_candidate = browser_portfolio
            if _ledger_candidate.get("rows"):
                try:
                    _ledger_positions = portfolio_positions(_ledger_candidate)
                    if abs(float(_ledger_positions["ibit_units"]) - float(verified_portfolio_positions["ibit_units"])) > 0.5:
                        broker_snapshot_ledger_warning = (
                            f"Broker snapshot shows {verified_portfolio_positions['ibit_units']:,.0f} IBIT units; "
                            f"the selected transaction ledger records {_ledger_positions['ibit_units']:,.0f}. "
                            "Current cash sizing uses the dated broker snapshot; reconcile the historical ledger separately."
                        )
                except (ValueError, TypeError, KeyError) as ledger_exc:
                    broker_snapshot_ledger_warning = (
                        f"The historical transaction ledger is not currently reconcilable ({ledger_exc}). "
                        "Current cash sizing uses the separate dated broker snapshot."
                    )
        except (ValueError, TypeError, KeyError) as exc:
            broker_snapshot_error = str(exc)
if (
    not portfolio_verified
    and not portfolio_storage_error
    and isinstance(server_portfolio, dict)
    and isinstance(server_portfolio.get("rows"), list)
    and len(server_portfolio.get("rows", [])) > 0
):
    try:
        verified_portfolio_positions = portfolio_positions(server_portfolio)
        portfolio_verified = True
    except Exception as exc:
        verified_portfolio_positions = None
        portfolio_ledger_error = f"{type(exc).__name__}: {exc}"

if portfolio_verified:
    portfolio_verification_reason = None
elif portfolio_storage_error:
    portfolio_verification_reason = f"Persistent portfolio storage error: {portfolio_storage_error}"
elif broker_snapshot_error:
    portfolio_verification_reason = f"Saved broker snapshot is invalid: {broker_snapshot_error}"
elif portfolio_ledger_error:
    portfolio_verification_reason = f"Saved transaction ledger is invalid: {portfolio_ledger_error}"
elif isinstance(browser_portfolio, dict) and browser_portfolio.get("rows") and not server_portfolio.get("rows"):
    portfolio_verification_reason = (
        "Only a browser-recovery copy is available. Save the portfolio to persistent server storage "
        "before DCA Today can calculate a cash-based amount."
    )
elif not server_portfolio.get("rows") and not server_portfolio.get("broker_snapshot"):
    portfolio_verification_reason = (
        "Persistent storage returned no saved broker snapshot or transaction ledger. "
        "Open My Portfolio and save the current portfolio to server storage."
    )
else:
    portfolio_verification_reason = "The saved portfolio has not passed authoritative verification."

st.title("Bitcoin Dynamic DCA V5.9 — Three-Pillar Research")
st.caption("Version 5.9 RESEARCH • R2 Valuation • Exceptional Bottom Zone • Halving Accumulation Zone • Persistent portfolio")
st.caption("Simple three-mode app • DCA Today • DCA Backtest • My Portfolio")

# ------------------------------------------------
# Sidebar
# ------------------------------------------------

with st.sidebar:
    st.header("Mode")

    mode = st.radio(
        "Analysis Mode",
        [
            "DCA Today",
            "DCA Backtest",
            "My Portfolio",
        ],
    )

    st.divider()

    active_smart_dca_curve, custom_curve_active = _multiplier_curve_controls(
        SMART_DCA_POINTS, "research_multiplier_curve_v2"
    )

    st.divider()

    if mode == "DCA Backtest":
        st.header("DCA Backtest")

        saved_bt = browser_state.get("backtest", {}) if isinstance(browser_state, dict) else {}
        # Execution timing is intentionally fixed after historical testing:
        # one purchase each Monday. Keep the internal engine value as "Weekly"
        # so the proven weekly calculations remain unchanged.
        dca_frequency = "Weekly"
        selected_day_name = "Monday"
        selected_day = 0
        dca_base_amount_aud = DEFAULT_FIXED_DCA_AUD
        st.markdown("**Execution: Monday DCA**")
        st.caption("One purchase each Monday. Daily and split execution were tested and did not improve BTC accumulation.")

        intelligent_dca_budget_aud = st.number_input(
            "Total Budget (AUD)",
            min_value=10_000.0,
            max_value=10_000_000.0,
            value=float(saved_bt.get("budget_aud", DEFAULT_INTELLIGENT_DCA_BUDGET_AUD)),
            step=10_000.0,
            format="%.0f",
            help="Plain DCA and Smart DCA both receive exactly this total budget.",
        )

        # Fixed, walk-forward-tested Smart DCA curve.
        low_risk_weight = SMART_DCA_LOW_RISK_WEIGHT
        high_risk_weight = SMART_DCA_HIGH_RISK_WEIGHT
        smart_dca_curve = active_smart_dca_curve

        dca_backtest_start_date = st.date_input(
            "Start Date", value=_parse_saved_date(saved_bt.get("start_date"), dt.date(2015, 1, 1)),
            min_value=dt.date(2012, 1, 1), max_value=dt.date.today(),
            format="DD/MM/YYYY", key="sidebar_dca_backtest_start_date",
        )
        dca_backtest_end_date = st.date_input(
            "End Date", value=_parse_saved_date(saved_bt.get("end_date"), dt.date.today()),
            min_value=dt.date(2012, 1, 1), max_value=dt.date.today(),
            format="DD/MM/YYYY", key="sidebar_dca_backtest_end_date",
        )
        if dca_backtest_start_date >= dca_backtest_end_date:
            st.error("Backtest Start Date must be before Backtest End Date.")

        total_capital_aud = 0.0
        frequency = dca_frequency

        st.caption(
            "Same budget and dates. Both strategies deploy sequentially every Monday; Smart DCA uses only information available at each execution."
        )
        browser_state["backtest"] = {
            "frequency": "Monday DCA",
            "budget_aud": float(intelligent_dca_budget_aud),
            "start_date": dca_backtest_start_date.isoformat(),
            "end_date": dca_backtest_end_date.isoformat(),
            "weekday": "Monday",
        }
        _save_browser_state(browser_state)

    elif mode == "DCA Today":
        st.header("DCA Today")
        if not portfolio_verified:
            st.error(
                "PURCHASE RECOMMENDATION BLOCKED — the authoritative saved portfolio "
                "has not passed verification. Cash-based sizing remains disabled."
            )
            st.warning(f"Exact verification reason: {portfolio_verification_reason}")
            st.caption(
                "To restore DCA Today, open My Portfolio → Current broker holdings and "
                "deployable reserve, save a dated Stake snapshot, and confirm the "
                "storage-verified success message. A browser-only recovery copy is "
                "not sufficient; this safeguard will not be bypassed."
            )
        elif verified_portfolio_positions.get("broker_snapshot"):
            _bs = verified_portfolio_positions["broker_snapshot"]
            st.info(
                f"Broker snapshot {_bs['as_of']}: A${_bs['cash_aud']:,.2f} cash now + "
                f"A${_bs['aaa_reserve_aud']:,.2f} AAA reserve "
                f"= A${_bs['deployable_reserve_aud']:,.2f} deployable. "
                "AAA is counted only because liquidation was explicitly confirmed. "
                "Snapshot is user-entered, not a live brokerage feed."
            )
            if broker_snapshot_ledger_warning:
                st.warning(broker_snapshot_ledger_warning)
        elif broker_snapshot_error:
            st.warning(f"Saved broker snapshot cannot authorise sizing: {broker_snapshot_error}")

        saved_today = browser_state.get("today", {}) if isinstance(browser_state, dict) else {}
        saved_portfolio = server_portfolio if portfolio_verified else {}

        starting_default = (
            float(verified_portfolio_positions["starting_capital_aud"])
            if portfolio_verified else 1_000.0
        )
        starting_capital_aud = st.number_input(
            "Starting Capital (AUD)",
            min_value=1_000.0, max_value=100_000_000.0,
            value=starting_default, step=10_000.0, format="%.0f",
            key="today_starting_capital",
            disabled=not portfolio_verified,
        )

        # Recompute available cash from the executed ledger; do not trust a
        # potentially stale cached capital_remaining_aud field.
        remaining_default = (
            float(verified_portfolio_positions["cash_remaining_aud"])
            if portfolio_verified else 0.0
        )

        remaining_capital_aud = st.number_input(
            "Deployable Reserve (cash + sellable AAA, AUD)" if verified_portfolio_positions and verified_portfolio_positions.get("broker_snapshot") else "Capital Remaining (AUD)",
            min_value=0.0, max_value=float(starting_capital_aud),
            value=min(float(starting_capital_aud), float(remaining_default)),
            step=5_000.0, format="%.0f",
            key="today_remaining_capital",
            disabled=not portfolio_verified,
        )
        if not portfolio_verified:
            # Ignore any stale Streamlit widget state while storage is unavailable.
            remaining_capital_aud = 0.0

        # Date persistence used to rely on browser LocalStorage only.
        # Read the independent, persistent Google/SQLite preference
        # BEFORE rendering the widget; never alter trade/portfolio rows.
        default_target = dt.date.today() + dt.timedelta(days=365 * 3)
        min_target = dt.date.today() + dt.timedelta(days=7)
        durable_target, date_load_error = load_dca_target_date("research")
        saved_target, has_user_target = choose_target_date(
            server_date=durable_target,
            browser_date=saved_today.get("target_date"),
            default_date=default_target,
            min_date=min_target,
        )
        target_deployment_date = st.date_input(
            "Strategy Review Date",
            value=saved_target,
            min_value=min_target,
            format="DD/MM/YYYY",
            key="research_today_target_date",
            help="Date to reassess the market thesis. Capital is not forced beyond the explicitly deployable amount.",
        )

        # Persist a real selected date immediately; migrate existing
        # browser-only choices once, but never save an autogenerated
        # three-year fallback as if the user selected it.
        if (has_user_target or target_deployment_date != default_target) and (
            durable_target != target_deployment_date.isoformat()
        ):
            saved_ok, date_save_error = save_dca_target_date(
                "research", target_deployment_date
            )
            if not saved_ok:
                st.warning(
                    "Your selected date is still available in this browser, "
                    "but could not be saved across devices: " +
                    str(date_save_error)
                )
        elif date_load_error:
            st.caption(
                "Date storage is currently unavailable. Existing "
                "browser settings are used until it reconnects."
            )


        preserved_capital_aud = st.number_input(
            "Capital to Preserve After Review (AUD)",
            min_value=0.0,
            max_value=float(remaining_capital_aud),
            value=min(
                float(remaining_capital_aud),
                max(0.0, float(saved_today.get("preserved_capital_aud", 0.0))),
            ),
            step=5_000.0,
            format="%.0f",
            key="today_preserved_capital",
            help="This amount is protected from ordinary pre-review DCA. Set A$0 to make all remaining capital deployable by the review date.",
        )

        low_risk_weight = SMART_DCA_LOW_RISK_WEIGHT
        high_risk_weight = SMART_DCA_HIGH_RISK_WEIGHT
        smart_dca_curve = active_smart_dca_curve

        st.caption(
            "Custom V5.9 multiplier curve is active."
            if custom_curve_active else
            "V5.9 default: 10× / 5× / 3× / 2× / 1.5× / 1× across risk bands; 0× from risk 0.40. No fixed weekly cap; purchases remain bounded by verified deployable cash and remaining deployment capital."
        )

        if portfolio_verified:
            browser_state["today"] = {
                "starting_capital_aud": float(starting_capital_aud),
                "remaining_capital_aud": float(remaining_capital_aud),
                "target_date": target_deployment_date.isoformat(),
                "preserved_capital_aud": float(preserved_capital_aud),
            }
            _save_browser_state(browser_state)

        # Compatibility values for the shared risk engine.
        total_capital_aud = float(starting_capital_aud)
        frequency = "Weekly"
        selected_day = dt.date.today().weekday()

    else:  # My Portfolio
        st.header("My Portfolio")
        # Compatibility values for the shared engine; portfolio mode does not run market calculations.
        starting_capital_aud = float(st.session_state.get("portfolio_starting_capital", 500000.0))
        remaining_capital_aud = float(st.session_state.get("portfolio_capital_remaining", starting_capital_aud))
        total_capital_aud = starting_capital_aud
        frequency = "Weekly"
        selected_day = dt.date.today().weekday()
        low_risk_weight = SMART_DCA_LOW_RISK_WEIGHT
        high_risk_weight = SMART_DCA_HIGH_RISK_WEIGHT
        smart_dca_curve = active_smart_dca_curve

    st.divider()
    st.caption(
        "The selected multiplier curve is used consistently by Backtest and DCA Today."
    )

    # Fixed calibrated engine defaults. These remain in code but are no longer user-facing.
    risk_model = "Research WF Power Law"
    base_dca_pct = 0.01
    max_period_pct = 0.05
    max_sell_pct_period = min(DEFAULT_MAX_SELL_PCT_PERIOD, 0.20)
    buy_threshold = DEFAULT_BUY_THRESHOLD
    sell_risk_threshold = DEFAULT_SELL_RISK_THRESHOLD

    regime_overlay = 0.0

    valuation_strength = DEFAULT_VALUATION_STRENGTH
    min_valuation_mult = DEFAULT_MIN_VALUATION_MULT
    max_valuation_mult = min(DEFAULT_MAX_VALUATION_MULT, 2.0)
    min_cash_reserve_pct = DEFAULT_MIN_CASH_RESERVE_PCT
    min_trade_aud = DEFAULT_MIN_TRADE_AUD
    fee_pct = DEFAULT_FEE_PCT
    min_days_between_sales = DEFAULT_MIN_DAYS_BETWEEN_SALES
    min_risk_components = DEFAULT_MIN_RISK_COMPONENTS
    require_weak_trend_for_sell = False

    trend_er_period = DEFAULT_TREND_ER_PERIOD
    trend_fast = DEFAULT_TREND_FAST
    trend_slow = DEFAULT_TREND_SLOW
    trend_range_period = DEFAULT_TREND_RANGE_PERIOD
    trend_band_mult = DEFAULT_TREND_BAND_MULT
    trend_buy_bull = DEFAULT_TREND_BUY_BULL
    trend_buy_neutral = DEFAULT_TREND_BUY_NEUTRAL
    trend_buy_bear = DEFAULT_TREND_BUY_BEAR
    trend_sell_bull = DEFAULT_TREND_SELL_BULL
    trend_sell_neutral = DEFAULT_TREND_SELL_NEUTRAL
    trend_sell_bear = DEFAULT_TREND_SELL_BEAR


    # ================================================================
# Dates / Parameters
# ================================================================

today = dt.datetime.now(timezone.utc).date()
genesis = dt.date(2009, 1, 3)

if mode == "DCA Backtest":
    start_date = dca_backtest_start_date
    end_date = dca_backtest_end_date
else:
    end_date = today
    start_date = today - dt.timedelta(days=365 * 11)


params = {
    "risk_model": risk_model,
    "frequency": frequency,
    "day_of_week": selected_day,
    "fund_cheap": DEFAULT_FUND_CHEAP,
    "fund_expensive": DEFAULT_FUND_EXPENSIVE,
    "pl_cheap": DEFAULT_PL_CHEAP,
    "pl_expensive": DEFAULT_PL_EXPENSIVE,
    "research_pl_min_weeks": RESEARCH_PL_MIN_WEEKS,
    "research_pl_refit_days": RESEARCH_PL_REFIT_DAYS,
    "total_capital_aud": total_capital_aud,
    "base_dca_pct": base_dca_pct,
    "pressure_strength": 0.0,
    "max_period_pct": max_period_pct,
    "min_cash_reserve_pct": min_cash_reserve_pct,
    "sell_threshold": 0.0,
    "max_sell_pct_period": max_sell_pct_period,
    "fee_pct": fee_pct,
    "regime_overlay": regime_overlay,
    "valuation_strength": valuation_strength,
    "min_valuation_mult": min_valuation_mult,
    "max_valuation_mult": max_valuation_mult,
    "pressure_cap": 1.0,
    "max_btc_weight": 1.0,
    "min_days_between_sales": min_days_between_sales,
    "buy_threshold": buy_threshold,
    "sell_risk_threshold": sell_risk_threshold,
    "min_trade_aud": min_trade_aud,
    "min_risk_components": min_risk_components,
    "price_position_window": DEFAULT_PRICE_POSITION_WINDOW,
    "risk_calibration_min_periods": DEFAULT_RISK_CALIBRATION_MIN_PERIODS,
    "risk_calibration_window": DEFAULT_RISK_CALIBRATION_WINDOW,
    "risk_calibration_blend": DEFAULT_RISK_CALIBRATION_BLEND,
    "absolute_risk_weight": DEFAULT_ABSOLUTE_RISK_WEIGHT,
    "relative_risk_weight": DEFAULT_RELATIVE_RISK_WEIGHT,
    "require_weak_trend_for_sell": require_weak_trend_for_sell,
    "trend_er_period": trend_er_period,
    "trend_fast": trend_fast,
    "trend_slow": trend_slow,
    "trend_range_period": trend_range_period,
    "trend_band_mult": trend_band_mult,
    "trend_buy_bull": trend_buy_bull,
    "trend_buy_neutral": trend_buy_neutral,
    "trend_buy_bear": trend_buy_bear,
    "trend_sell_bull": trend_sell_bull,
    "trend_sell_neutral": trend_sell_neutral,
    "trend_sell_bear": trend_sell_bear,
    "start_date": dt.datetime.combine(
        start_date,
        dt.time.min,
        tzinfo=timezone.utc,
    ),
    "end_date": dt.datetime.combine(
        end_date,
        dt.time.max,
        tzinfo=timezone.utc,
    ),
}


# Hard UI guard: strict BUY/HOLD/SELL requires a non-overlapping HOLD zone.
if buy_threshold >= sell_risk_threshold:
    st.error(
        "Invalid risk bands: BUY threshold must be lower than SELL threshold. "
        "Please adjust the sidebar controls."
    )
    st.stop()


# ================================================================
# Historical Backtest
# ================================================================

# ================================================================
# DCA Backtest
# ================================================================

if mode == "DCA Backtest":

    if dca_backtest_start_date >= dca_backtest_end_date:
        st.error("Backtest Start Date must be before Backtest End Date.")
        st.stop()

    params["start_date"] = dt.datetime.combine(
        dca_backtest_start_date, dt.time.min, tzinfo=timezone.utc
    )
    params["end_date"] = dt.datetime.combine(
        dca_backtest_end_date, dt.time.max, tzinfo=timezone.utc
    )
    params["day_of_week"] = selected_day

    with st.spinner("Loading historical BTC and AUD/USD data..."):
        research_fetch_start = min(
            pd.Timestamp(params["start_date"], tz="UTC")
            if pd.Timestamp(params["start_date"]).tzinfo is None
            else pd.Timestamp(params["start_date"]).tz_convert("UTC"),
            RESEARCH_PL_HISTORY_START,
            pd.Timestamp(GENESIS_DATE),
        )
        df_full = fetch_btc_history(research_fetch_start, params["end_date"])
        fx_series = fetch_aud_usd_rates(params["start_date"], params["end_date"])
        bg_token = get_bgeometrics_token()
        bg_data = fetch_bgeometrics_bundle(
            params["start_date"] - timedelta(days=300),
            params["end_date"],
            bg_token,
        )

    if df_full.empty:
        st.error("No BTC price data was returned.")
        st.stop()

    df_full = align_fx_to_dates(df_full, fx_series)
    df_full = merge_bgeometrics(df_full, bg_data)

    with st.spinner("Running causal equal-budget Plain DCA vs V5.9 Research Smart DCA..."):
        plain_raw, _ = simulate_dca_backtest(
            df_full, params, DEFAULT_FIXED_DCA_AUD, dca_frequency, "Plain DCA"
        )
        smart_raw, _ = simulate_dca_backtest(
            df_full, params, DEFAULT_FIXED_DCA_AUD, dca_frequency,
            "Risk-Scaled DCA", risk_curve=smart_dca_curve
        )

        capital_target = float(intelligent_dca_budget_aud)
        plain_df, plain_sm = apply_causal_budget_allocator(
            plain_raw, total_budget_aud=capital_target,
            fee_pct=params.get("fee_pct", 0.0)
        )
        smart_df, smart_sm = apply_causal_budget_allocator(
            smart_raw, total_budget_aud=capital_target,
            fee_pct=params.get("fee_pct", 0.0)
        )
        challenger_df, challenger_sm = apply_three_pillar_allocator(
            smart_raw, total_budget_aud=capital_target,
            fee_pct=params.get("fee_pct", 0.0)
        )
        ma200_df, ma200_sm = apply_below_200wma_carry_allocator(
            smart_raw, total_budget_aud=capital_target,
            fee_pct=params.get("fee_pct", 0.0)
        )
        recent_check = validate_smart_dca_recent_period(
            df_full, params, dca_frequency, capital_target, recent_fraction=0.30,
            risk_curve=smart_dca_curve
        )
        # Full-cycle buy/sell test uses the same scored historical dates and initial
        # AUD capital as the benchmark. A transparent 0.10% fee is charged per side.
        cycle_fee_pct = 0.001
        cycle_df, cycle_sm = simulate_next_observation_strategy(
            smart_raw.set_index("date")[["btc_price_aud", "risk_score"]].copy(),
            starting_capital_aud=capital_target,
            buy_threshold=DEFAULT_BUY_THRESHOLD,
            sell_threshold=DEFAULT_SELL_RISK_THRESHOLD,
            max_buy_pct_period=0.05,
            max_sell_pct_period=min(DEFAULT_MAX_SELL_PCT_PERIOD, 0.20),
            fee_pct=cycle_fee_pct,
            min_trade_aud=DEFAULT_MIN_TRADE_AUD,
        )
        buy_hold_sm = simulate_buy_and_hold_benchmark(
            smart_raw.set_index("date")[["btc_price_aud"]].copy(),
            starting_capital_aud=capital_target,
            fee_pct=cycle_fee_pct,
        )
        cycle_input = smart_raw.set_index("date")[["btc_price_aud", "risk_score"]].copy()
        sweep_leaderboard, sweep_winner, holdout_df, holdout_sm, holdout_benchmark = (
            walk_forward_parameter_sweep(
                cycle_input,
                starting_capital_aud=capital_target,
                fee_pct=cycle_fee_pct,
                split_fraction=0.70,
                buy_thresholds=(0.15, 0.25, 0.35),
                sell_thresholds=(0.65, 0.75, 0.85),
                max_buy_pct_periods=(0.02, 0.05, 0.10),
                max_sell_pct_periods=(0.10, 0.20, 0.25),
                min_trade_aud=DEFAULT_MIN_TRADE_AUD,
            )
        )
        if not holdout_df.empty and holdout_benchmark:
            holdout_df["buy_hold_equity_aud"] = (
                (capital_target * (1.0 - cycle_fee_pct))
                / float(holdout_benchmark["entry_price_aud"])
            ) * pd.to_numeric(holdout_df["btc_price_aud"], errors="coerce")
        if not cycle_df.empty and buy_hold_sm:
            cycle_df["buy_hold_equity_aud"] = (
                (capital_target * (1.0 - cycle_fee_pct))
                / float(buy_hold_sm["entry_price_aud"])
            ) * pd.to_numeric(cycle_df["btc_price_aud"], errors="coerce")
            cycle_df["buy_hold_equity_aud"] = cycle_df["buy_hold_equity_aud"].fillna(
                capital_target
            )

    if not plain_sm or not smart_sm or not challenger_sm or not ma200_sm:
        st.error("Not enough historical data for this DCA Backtest.")
        st.stop()

    btc_adv = (
        (smart_sm["btc_held"] / plain_sm["btc_held"] - 1.0) * 100.0
        if plain_sm["btc_held"] > 0 else np.nan
    )
    cost_adv = (
        (1.0 - smart_sm["avg_cost_aud"] / plain_sm["avg_cost_aud"]) * 100.0
        if plain_sm["avg_cost_aud"] > 0 else np.nan
    )
    value_adv = (
        (smart_sm["btc_value_aud"] / plain_sm["btc_value_aud"] - 1.0) * 100.0
        if plain_sm["btc_value_aud"] > 0 else np.nan
    )
    challenger_vs_r2 = (
        (challenger_sm["btc_held"] / smart_sm["btc_held"] - 1.0) * 100.0
        if smart_sm["btc_held"] > 0 else np.nan
    )
    challenger_vs_plain = (
        (challenger_sm["btc_held"] / plain_sm["btc_held"] - 1.0) * 100.0
        if plain_sm["btc_held"] > 0 else np.nan
    )
    challenger_events = int((challenger_df.get("bottom_challenger_event", pd.Series(dtype=str)) != "NONE").sum())
    ma200_vs_plain = (
        (ma200_sm["btc_held"] / plain_sm["btc_held"] - 1.0) * 100.0
        if plain_sm["btc_held"] > 0 else np.nan
    )
    ma200_vs_r2 = (
        (ma200_sm["btc_held"] / smart_sm["btc_held"] - 1.0) * 100.0
        if smart_sm["btc_held"] > 0 else np.nan
    )
    ma200_total_value_vs_plain = (
        (ma200_sm["total_value_including_cash_aud"] / plain_sm["btc_value_aud"] - 1.0) * 100.0
        if plain_sm["btc_value_aud"] > 0 else np.nan
    )

    st.header("Simple DCA Backtest")
    st.caption(
        f"Same A${capital_target:,.0f} budget • Monday DCA • "
        f"{dca_backtest_start_date.strftime('%d/%m/%Y')} to "
        f"{dca_backtest_end_date.strftime('%d/%m/%Y')}"
    )

    p1, p2, p3, p4 = st.columns(4)
    with p1:
        st.subheader("Plain DCA")
        st.metric("BTC Accumulated", f"{plain_sm['btc_held']:.6f}")
        st.metric("Average Cost", f"A${plain_sm['avg_cost_aud']:,.0f}")
        st.metric("Ending Value", f"A${plain_sm['btc_value_aud']:,.0f}")
        st.metric("ROI", f"{plain_sm['roi_pct']:+.2f}%")

    with p2:
        st.subheader("Frozen R2")
        st.metric("BTC Accumulated", f"{smart_sm['btc_held']:.6f}", delta=f"{btc_adv:+.2f}% vs Plain")
        st.metric("Average Cost", f"A${smart_sm['avg_cost_aud']:,.0f}")
        st.metric("Ending Value", f"A${smart_sm['btc_value_aud']:,.0f}")
        st.metric("ROI", f"{smart_sm['roi_pct']:+.2f}%")

    with p3:
        st.subheader("Bottom Challenger")
        st.metric("BTC Accumulated", f"{challenger_sm['btc_held']:.6f}", delta=f"{challenger_vs_r2:+.2f}% vs R2")
        st.metric("Average Cost", f"A${challenger_sm['avg_cost_aud']:,.0f}")
        st.metric("Ending Value", f"A${challenger_sm['btc_value_aud']:,.0f}")
        st.metric("Staged Events", f"{challenger_events}")

    with p4:
        st.subheader("Below 200 WMA")
        st.metric("BTC Accumulated", f"{ma200_sm['btc_held']:.6f}", delta=f"{ma200_vs_plain:+.2f}% vs Plain")
        st.metric("Average Cost", "n/a" if ma200_sm["btc_held"] <= 0 else f"A${ma200_sm['avg_cost_aud']:,.0f}")
        st.metric("Capital Invested", f"A${ma200_sm['total_invested_aud']:,.0f}")
        st.metric("Cash Remaining", f"A${ma200_sm['cash_remaining_aud']:,.0f}")
        st.metric("Total Value + Cash", f"A${ma200_sm['total_value_including_cash_aud']:,.0f}")
        st.metric("Qualifying Mondays", f"{ma200_sm['eligible_week_count']}")


    st.subheader("Full-Cycle Profit Research")
    st.caption(
        "Research-only buy/sell simulation versus buy-and-hold, using the same initial AUD "
        "capital and historical window. Fees are 0.10% per transaction side; spread, slippage "
        "and tax are not included. Signals use the prior observation's risk score and execute at the current observation's close."
    )
    if cycle_sm and buy_hold_sm:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Cycle Strategy Ending Equity", f"A${cycle_sm['ending_equity_aud']:,.0f}")
        c2.metric(
            "Cycle Strategy Net P&L", f"A${cycle_sm['total_pnl_aud']:+,.0f}",
            delta=f"{cycle_sm['total_return_pct']:+.2f}%"
        )
        c3.metric("Realised P&L", f"A${cycle_sm['realized_pnl_aud']:+,.0f}")
        c4.metric("Cash Remaining", f"A${cycle_sm['cash_remaining_aud']:,.0f}")
        bh1, bh2, bh3, bh4 = st.columns(4)
        bh1.metric("Buy-and-Hold Ending Equity", f"A${buy_hold_sm['ending_equity_aud']:,.0f}")
        bh2.metric("Buy-and-Hold Net P&L", f"A${buy_hold_sm['total_pnl_aud']:+,.0f}")
        bh3.metric("Cycle BTC Held", f"{cycle_sm['btc_held']:.6f}")
        bh4.metric("Cycle Fees", f"A${cycle_sm['fees_aud']:,.0f}")
        if not cycle_df.empty:
            equity_chart = cycle_df.set_index("date")[["equity_aud", "buy_hold_equity_aud"]].rename(
                columns={"equity_aud": "Risk-triggered buy/sell", "buy_hold_equity_aud": "Buy and hold"}
            )
            st.line_chart(equity_chart, y_label="Portfolio equity (AUD)")
        with st.expander("Full-cycle transaction history", expanded=False):
            cycle_cols = [
                "date", "btc_price_aud", "risk_score", "action", "buy_gross_aud",
                "sell_gross_aud", "fees_aud", "btc_held", "cash_aud", "equity_aud",
                "realized_pnl_aud", "unrealized_pnl_aud", "total_pnl_aud",
            ]
            st.dataframe(cycle_df[[col for col in cycle_cols if col in cycle_df.columns]].tail(300),
                         width="stretch", hide_index=True)
            cycle_csv = cycle_df.to_csv(index=False).encode("utf-8")
            st.download_button(
                "Download Full-Cycle Research CSV", cycle_csv,
                file_name="btc_v5_9_full_cycle_profit_research.csv", mime="text/csv"
            )
        advantage_aud = cycle_sm["ending_equity_aud"] - buy_hold_sm["ending_equity_aud"]
        st.info(
            f"Cycle strategy ending equity is A${advantage_aud:+,.0f} versus buy-and-hold for this window. "
            "This is a historical result, not evidence of future outperformance; evaluate multiple cycles "
            "and out-of-sample periods before changing live settings."
        )

        st.subheader("Chronological Parameter Selection and Holdout Test")
        st.caption(
            "The first 70% of dates select parameters from a fixed 81-combination grid. "
            "The final 30% is evaluated once with fresh starting capital; holdout results do not "
            "select the parameters. The split is chronological, not random."
        )
        if sweep_winner and holdout_sm and holdout_benchmark:
            split_pos = int(len(cycle_input) * 0.70)
            st.write(
                f"**Training window:** {cycle_input.index[0].date()} to "
                f"{cycle_input.index[split_pos - 1].date()}  "
                f"**Holdout:** {pd.Timestamp(holdout_df['date'].min()).date()} to {pd.Timestamp(holdout_df['date'].max()).date()}"
            )
            p1, p2, p3, p4 = st.columns(4)
            p1.metric("Holdout Strategy Equity", f"A${holdout_sm['ending_equity_aud']:,.0f}")
            p2.metric("Holdout Strategy P&L", f"A${holdout_sm['total_pnl_aud']:+,.0f}")
            p3.metric("Holdout Buy-and-Hold Equity", f"A${holdout_benchmark['ending_equity_aud']:,.0f}")
            p4.metric(
                "Holdout Advantage",
                f"A${holdout_sm['ending_equity_aud'] - holdout_benchmark['ending_equity_aud']:+,.0f}"
            )
            st.write(
                "Training-selected settings: "
                f"buy risk < {sweep_winner['buy_threshold']:.2f}, "
                f"sell risk > {sweep_winner['sell_threshold']:.2f}, "
                f"max buy {sweep_winner['max_buy_pct_period']:.0%} of starting capital per observation, "
                f"max sell {sweep_winner['max_sell_pct_period']:.0%} of BTC per observation."
            )
            if not holdout_df.empty and "buy_hold_equity_aud" in holdout_df:
                holdout_chart = holdout_df.set_index("date")[
                    ["equity_aud", "buy_hold_equity_aud"]
                ].rename(columns={
                    "equity_aud": "Selected strategy (holdout)",
                    "buy_hold_equity_aud": "Buy and hold (holdout)",
                })
                st.line_chart(holdout_chart, y_label="Holdout equity (AUD)")
            with st.expander("Training leaderboard (parameters ranked on training only)", expanded=False):
                st.dataframe(sweep_leaderboard.head(20), width="stretch", hide_index=True)
                st.download_button(
                    "Download Parameter Sweep CSV",
                    sweep_leaderboard.to_csv(index=False).encode("utf-8"),
                    file_name="btc_v5_9_cycle_parameter_sweep.csv",
                    mime="text/csv",
                )
            st.warning(
                "A single 70/30 split is only a first guard against overfitting. "
                "This holdout starts with fresh cash and no BTC position, so it is an independent-window "
                "transfer test, not a continuous live portfolio simulation. Do not promote settings from this alone."
            )
        else:
            st.warning("The chronological parameter sweep could not run; too few valid historical observations.")
    else:
        st.warning("Full-cycle comparison could not run because valid scored price observations were unavailable.")

    st.subheader("Verdict")
    if challenger_vs_r2 > 0:
        st.success(
            f"Bottom Challenger accumulated {challenger_vs_r2:+.2f}% more BTC than frozen R2 "
            f"and {challenger_vs_plain:+.2f}% versus Plain DCA for the same A${capital_target:,.0f} budget."
        )
    elif challenger_vs_r2 < 0:
        st.warning(
            f"Bottom Challenger accumulated {abs(challenger_vs_r2):.2f}% less BTC than frozen R2 in this period. "
            "R2 remains the control; the challenger is not promoted automatically."
        )
    else:
        st.info("Bottom Challenger and frozen R2 accumulated the same BTC in this period.")
    st.caption(
        "Research-only overlay: 3x initial exceptional entry • 4x each new ≥15% lower capitulation stage "
        "while confluence remains exceptional • 3x recent recovery confirmation • no fixed reserve • no all-in."
    )

    st.subheader("Below-200-WMA Research Rule")
    if ma200_sm["eligible_week_count"] <= 0:
        st.warning("No qualifying Monday occurred after a complete prior-week 200 WMA became available.")
    else:
        st.info(
            f"The causal below-200-WMA rule bought on {ma200_sm['eligible_week_count']} Mondays, "
            f"invested A${ma200_sm['total_invested_aud']:,.0f}, retained "
            f"A${ma200_sm['cash_remaining_aud']:,.0f} cash, and accumulated "
            f"{ma200_sm['btc_held']:.6f} BTC ({ma200_vs_plain:+.2f}% vs Plain; "
            f"{ma200_vs_r2:+.2f}% vs R2). Total ending value including cash was "
            f"{ma200_total_value_vs_plain:+.2f}% versus Plain DCA."
        )
    st.caption(
        "Rule definition: each Monday receives an equal scheduled budget slice. Above the prior completed "
        "200-week MA, the slice stays in cash. On the next Monday below that MA, accumulated slices are bought. "
        "Untriggered cash remains cash at the end; there is no final forced purchase and no future-price look-ahead."
    )

    if recent_check:
        st.subheader("Recent 30% Validation")
        r1, r2, r3 = st.columns(3)
        r1.metric("Validation Budget", f"A${recent_check['budget_aud']:,.0f}")
        r2.metric("Plain DCA BTC", f"{recent_check['plain_btc']:.6f}")
        r3.metric(
            "Smart DCA BTC", f"{recent_check['smart_btc']:.6f}",
            delta=f"{recent_check['btc_advantage_pct']:+.2f}% vs Plain"
        )
        if recent_check["btc_advantage_pct"] > 0:
            st.success("Smart DCA also beat Plain DCA in the most recent 30% of the test period.")
        else:
            st.info("Smart DCA did not beat Plain DCA in the most recent 30% of the test period.")

    with st.expander("How Smart DCA works", expanded=False):
        st.write(
            "Smart DCA concentrates purchases in lower-risk periods rather than buying the same amount every week. "
            "Under the default curve, risk 0.40 and above receives a 0× multiplier. "
            "The backtest normalizes total deployment to the same budget as Plain DCA; this is a historical comparison, not a live cash recommendation."
        )
        curve_df = pd.DataFrame(smart_dca_curve, columns=["Risk", "Relative Weight"])
        curve_df["Relative Weight"] = curve_df["Relative Weight"].map(lambda x: f"{x:.2f}x")
        st.dataframe(curve_df, width="stretch", hide_index=True)

    with st.expander("Below-200-WMA detailed activity", expanded=False):
        ma200_detail_cols = [
            "date", "price_usd", "weekly_ma200_strict_prior", "below_200wma",
            "signal", "scheduled_slice_aud", "carried_cash_before_buy_aud",
            "actual_buy_aud", "btc_bought", "btc_held",
            "cumulative_invested_aud", "cash_remaining_aud",
            "total_value_including_cash_aud", "avg_cost_aud",
        ]
        ma200_detail = ma200_df[[col for col in ma200_detail_cols if col in ma200_df.columns]].copy()
        st.dataframe(ma200_detail.tail(250), width="stretch", hide_index=True)

    with st.expander("Detailed activity", expanded=False):
        detail_cols = [
            "date", "price_usd", "risk_score", "continuous_valuation_risk",
            "bottom_challenger_exceptional_zone", "bottom_challenger_category_votes",
            "bottom_challenger_price_position", "bottom_challenger_event",
            "r2_dca_multiplier", "challenger_multiplier_applied",
            "actual_buy_aud", "btc_bought", "btc_held",
            "cumulative_invested_aud", "avg_cost_aud"
        ]
        challenger_detail = challenger_df[[c for c in detail_cols if c in challenger_df.columns]].copy()
        st.dataframe(challenger_detail.tail(250), width="stretch", hide_index=True)

    plain_csv = plain_df.to_csv(index=False).encode("utf-8")
    smart_csv = smart_df.to_csv(index=False).encode("utf-8")
    challenger_csv = challenger_df.to_csv(index=False).encode("utf-8")
    ma200_csv = ma200_df.to_csv(index=False).encode("utf-8")
    d1, d2, d3, d4 = st.columns(4)
    d1.download_button(
        "Download Plain DCA CSV", plain_csv,
        file_name="btc_v5_1_plain_dca.csv", mime="text/csv"
    )
    d2.download_button(
        "Download Frozen R2 CSV", smart_csv,
        file_name="btc_v5_9_r2_frozen.csv", mime="text/csv"
    )
    d3.download_button(
        "Download Bottom Challenger CSV", challenger_csv,
        file_name="btc_v5_9_r2_bottom_challenger.csv", mime="text/csv"
    )
    d4.download_button(
        "Download Below-200-WMA CSV", ma200_csv,
        file_name="btc_v5_9_below_200wma.csv", mime="text/csv"
    )


# ================================================================

# ================================================================
# DCA Today
# ================================================================

elif mode == "DCA Today":
    now_utc = dt.datetime.now(timezone.utc)
    # V5.9 Research Power Law is expanding from the fixed research-history start.
    # This makes today's fit consistent with historical backtests regardless of the
    # selected DCA start date.
    lookback_start = RESEARCH_PL_HISTORY_START.to_pydatetime()

    with st.spinner("Calculating today's BTC valuation risk..."):
        df_today = fetch_btc_history(lookback_start, now_utc)
        fx_today = fetch_aud_usd_rates(lookback_start, now_utc)
        # DCA Today must remain available even when optional specialist APIs
        # are slow, quota-limited or unavailable. Core R2 and locally derived
        # bottom evidence run from BTC/FX history; missing MVRV/Fear inputs stay
        # explicitly unavailable instead of blocking the Streamlit worker.
        bg_today = pd.DataFrame()

    if df_today.empty:
        st.error("No BTC price data was returned.")
        st.stop()

    df_today = align_fx_to_dates(df_today, fx_today)
    df_today = merge_bgeometrics(df_today, bg_today)
    risk_today_df = add_risk_indicators(df_today, risk_model, params)

    # Size from the latest fully closed UTC day only. Provider APIs may
    # expose a changing partial row for the current UTC date; allowing that row
    # into risk sizing makes the weekly recommendation drift intraday.
    closed_utc_cutoff = pd.Timestamp(now_utc.date(), tz="UTC")
    risk_index_utc = pd.to_datetime(risk_today_df.index, utc=True)
    risk_today_closed = risk_today_df.loc[risk_index_utc < closed_utc_cutoff].copy()
    valid_today = risk_today_closed.dropna(subset=["risk_score", "price"])
    if valid_today.empty:
        st.error("Today's risk score could not be calculated from the available data.")
        st.stop()

    latest = valid_today.iloc[-1]
    current_risk = float(latest["risk_score"])
    current_research_display_risk = display_research_risk(current_risk)
    current_display_risk = float(latest.get("continuous_valuation_risk", np.nan))
    current_bottom_zone = float(latest.get("bottom_zone_score", np.nan))
    current_bottom_confidence = float(latest.get("bottom_confidence_score", np.nan))
    current_bottom_label = str(latest.get("bottom_confidence_label", "n/a"))
    current_bull = bool(latest.get("weekly_bull_confirmed", False))
    current_bull_age = float(latest.get("bull_age_weeks", np.nan))
    current_cycle_stage = str(latest.get("cycle_stage", "BEAR / UNCONFIRMED"))
    current_challenger_zone = bool(latest.get("bottom_challenger_exceptional_zone", False))
    current_challenger_votes = int(latest.get("bottom_challenger_category_votes", 0) or 0)
    current_challenger_price_position = float(latest.get("bottom_challenger_price_position", np.nan))
    current_challenger_event = str(latest.get("bottom_challenger_week_event", latest.get("bottom_challenger_event", "NONE")))
    current_challenger_event_mult = float(latest.get("bottom_challenger_week_multiplier", latest.get("bottom_challenger_event_multiplier", np.nan)))
    current_weekly_ma50 = float(latest.get("weekly_ma50", np.nan))
    current_weekly_ma200 = float(latest.get("weekly_ma200", np.nan))

    # V5.9 R2 visibility layer: preserve the bounded 0..1 sizing score, but also
    # expose the underlying Power Law residual so Risk 0 / Risk 1 do not hide
    # how far valuation sits beyond the clamp boundary. This is DISPLAY ONLY.
    current_pl_residual = float(latest.get("power_law_residual", np.nan))
    current_pl_fair_usd = float(latest.get("fair_value", np.nan))
    current_pl_slope = float(latest.get("power_law_slope", np.nan))
    current_pl_intercept = float(latest.get("power_law_intercept", np.nan))
    pl_cheap_threshold = float(params.get("pl_cheap", DEFAULT_PL_CHEAP))
    pl_expensive_threshold = float(params.get("pl_expensive", DEFAULT_PL_EXPENSIVE))
    pl_span = pl_expensive_threshold - pl_cheap_threshold
    unclipped_pl_position = (
        (current_pl_residual - pl_cheap_threshold) / pl_span
        if np.isfinite(current_pl_residual) and pl_span > 0 else np.nan
    )
    price_vs_pl_fair_pct = (
        (10.0 ** current_pl_residual - 1.0) * 100.0
        if np.isfinite(current_pl_residual) else np.nan
    )
    risk0_boundary_ratio = 10.0 ** pl_cheap_threshold
    risk1_boundary_ratio = 10.0 ** pl_expensive_threshold
    if np.isfinite(current_pl_residual) and current_pl_residual <= pl_cheap_threshold:
        boundary_depth_pct = (1.0 - 10.0 ** (current_pl_residual - pl_cheap_threshold)) * 100.0
        boundary_depth_label = "Below Risk-0 boundary"
        boundary_depth_text = f"{boundary_depth_pct:.1f}% deeper"
    elif np.isfinite(current_pl_residual) and current_pl_residual >= pl_expensive_threshold:
        boundary_depth_pct = (10.0 ** (current_pl_residual - pl_expensive_threshold) - 1.0) * 100.0
        boundary_depth_label = "Above Risk-1 boundary"
        boundary_depth_text = f"{boundary_depth_pct:.1f}% higher"
    elif np.isfinite(current_pl_residual):
        boundary_depth_pct = np.nan
        boundary_depth_label = "Clamp status"
        boundary_depth_text = "Inside 0–1 range"
    else:
        boundary_depth_pct = np.nan
        boundary_depth_label = "Clamp status"
        boundary_depth_text = "n/a"

    current_price_usd = float(latest["price"])
    usd_per_aud = float(latest["usd_per_aud"]) if pd.notna(latest.get("usd_per_aud", np.nan)) else np.nan
    historical_price_aud = current_price_usd / usd_per_aud if np.isfinite(usd_per_aud) and usd_per_aud > 0 else np.nan

    # Display a fresh spot price where available. The risk engine continues to use
    # the historical/closed data above, so a live quote cannot change the risk score.
    live_price_aud = fetch_live_btc_aud()
    current_price_aud = live_price_aud if np.isfinite(live_price_aud) else historical_price_aud
    price_is_live = bool(np.isfinite(live_price_aud))

    risk_weight = float(risk_band_multiplier(smart_dca_curve, current_risk))
    # Apply the selected risk-band multiplier without an additional 1.00x clamp.
    paced_risk_weight = risk_weight

    # Opportunity rarity: use weekly historical risk observations available up
    # to today. This estimates how often BTC has been at least as cheap as now.
    if isinstance(valid_today.index, pd.DatetimeIndex):
        rarity_source = _model.completed_weekly_last(
            valid_today["risk_score"], as_of=valid_today.index[-1]
        )
    elif "date" in valid_today.columns:
        rarity_source = valid_today.set_index("date")["risk_score"].resample("W-MON").last().dropna()
    else:
        # Safe fallback: use observations in their existing chronological order.
        rarity_source = valid_today["risk_score"].dropna()
    # The historical R2 score is transformed only for the Research display;
    # all calculations and rarity comparisons continue to use the raw score.
    # Display-only nonlinear scale: compress the full 0..1 R2 score into 0..0.40.
    # The raw score remains authoritative for sizing, rarity, backtests and safety gates.
    display_source = display_research_risk_series(rarity_source)
    _display_now = current_research_display_risk
    _display_txt = f"Research display risk {current_research_display_risk:.3f}/0.400"
    rarity = opportunity_rarity_from_history(rarity_source, current_risk)
    # V5.9 Research: rarity is decision-support context only. Risk Score alone controls sizing.
    effective_weight = risk_weight

    days_remaining = max((target_deployment_date - dt.date.today()).days, 7)
    weeks_remaining = max(days_remaining / 7.0, 1.0)

    opportunity = lower_risk_opportunity_stats(
        rarity_source, current_risk, min(weeks_remaining, 156.0)
    )

    deployable_before_review = max(
        0.0, float(remaining_capital_aud) - float(preserved_capital_aud)
    )
    normal_weekly_allowance = deployable_before_review / weeks_remaining
    recommended_buy = (
        min(deployable_before_review, max(0.0, normal_weekly_allowance * paced_risk_weight))
        if portfolio_verified else 0.0
    )
    # The independent Bottom Challenger remains a separate research overlay;
    # its eligibility is blocked at risk >= 0.40 and its amount remains bounded by verified deployable cash.
    current_halving_clock_days = int((pd.Timestamp(now_utc.date()) - pd.Timestamp("2024-04-20")).days)
    current_halving_accumulation_zone = (
        HALVING_ACCUMULATION_START_DAY <= current_halving_clock_days <= HALVING_ACCUMULATION_END_DAY
    )
    halving_timing_weight = paced_risk_weight
    # Safety guard: event multipliers may front-load only while the
    # Exceptional Bottom Zone is currently active. A carried-forward recovery
    # event can remain visible for context, but must not trigger a 3x/4x buy
    # when the dashboard says the zone is inactive.
    # Keep the live UI resilient if a deployment has an older cached
    # research_model module. Only a live exceptional-zone entry event may
    # front-load; recovery/unknown events fall back to the paced risk weight.
    _eligible_challenger_events = {"INITIAL EXCEPTIONAL ZONE", "LOWER CAPITULATION STAGE"}
    _zone_is_active = (
        False if pd.isna(current_challenger_zone) else bool(current_challenger_zone)
    )
    try:
        _event_multiplier = float(current_challenger_event_mult)
    except (TypeError, ValueError):
        _event_multiplier = float("nan")
    _event_is_eligible = (
        _zone_is_active
        and str(current_challenger_event).strip().upper() in _eligible_challenger_events
        and np.isfinite(_event_multiplier)
        and _event_multiplier > 0
        and current_risk < 0.40
    )
    challenger_weight = (
        max(paced_risk_weight, _event_multiplier)
        if _event_is_eligible else paced_risk_weight
    )
    challenger_recommended_buy = (
        min(deployable_before_review, max(0.0, normal_weekly_allowance * challenger_weight))
        if portfolio_verified else 0.0
    )

    # Compare live capped recommendation with the separate research bands.
    # Never silently promote candidate allocation into live sizing or ntfy.
    _sizing_observation_date = pd.Timestamp(latest.name).date()
    _sizing_observation_age_days = (now_utc.date() - _sizing_observation_date).days
    _aggressive_preview = aggressive_candidate_preview(
        sizing_risk=current_risk,
        base_weekly_aud=normal_weekly_allowance,
        deployable_aud=deployable_before_review,
        starting_capital_aud=starting_capital_aud,
        risk_observation_age_days=_sizing_observation_age_days,
    )

    # Better-entry probability is informational only in V5.9 Research.
    # It never overrides the Risk Score sizing curve.
    extreme_all_in_eligible = False

    risk_label = (
        "VERY LOW" if current_risk <= 0.20 else
        "LOW" if current_risk <= 0.40 else
        "NEUTRAL" if current_risk <= 0.60 else
        "HIGH" if current_risk <= 0.80 else
        "VERY HIGH"
    )
    valuation_risk_label = continuous_valuation_risk_label(current_display_risk)
    deployed = max(float(starting_capital_aud) - float(remaining_capital_aud), 0.0)
    remaining_after = max(float(remaining_capital_aud) - challenger_recommended_buy, 0.0)

    _purchase_display = dca_purchase_display(
        portfolio_verified=portfolio_verified,
        risk_multiplier=risk_weight,
        effective_multiplier=challenger_weight,
        recommended_buy_aud=challenger_recommended_buy,
        base_allowance_aud=normal_weekly_allowance,
        remaining_capital_aud=remaining_capital_aud,
        portfolio_verification_reason=portfolio_verification_reason,
        no_buy_threshold=0.40,
    )
    purchase_status = _purchase_display["amount"]
    purchase_pill = _purchase_display["pill"]
    purchase_pill_class = _purchase_display["pill_class"]
    purchase_sub = _purchase_display["sub"]
    allowance_display = _purchase_display["allowance"]
    remaining_display = _purchase_display["remaining"]
    purchase_reason_title = _purchase_display["reason_title"]
    purchase_reason_sub = _purchase_display["reason_sub"]

    st.header("DCA Today")

    # ------------------------------------------------------------------
    # Decision-first visual dashboard (UI only)
    # ------------------------------------------------------------------
    # This section intentionally uses lightweight HTML/CSS so the live
    # Streamlit app closely matches the approved dashboard mock-up. It does
    # not alter any strategy calculations or state.
    st.markdown(
        """
        <style>
        .v59-wrap {margin-top:.15rem; margin-bottom:.55rem;}
        .v59-hero {
            display:grid; grid-template-columns:1.25fr .78fr 1.22fr;
            gap:0; border:1.5px solid #00e58b; border-radius:15px;
            background:linear-gradient(135deg,#06291f 0%,#071c23 45%,#061922 100%);
            box-shadow:0 0 0 1px rgba(0,229,139,.08), 0 8px 26px rgba(0,0,0,.22);
            overflow:hidden;
        }
        .v59-hero > div {padding:20px 24px; min-height:188px;}
        .v59-hero > div + div {border-left:1px solid rgba(69,216,196,.38);}
        .v59-title {font-size:1.15rem; font-weight:800; margin-bottom:4px; color:#f4f7fb;}
        .v59-big {font-size:3.55rem; line-height:1.03; font-weight:900; color:#23e99a; letter-spacing:-.035em;}
        .v59-mult {font-size:3.25rem; line-height:1.05; font-weight:900; color:#52bfff; letter-spacing:-.035em;}
        .v59-sub {font-size:.92rem; color:#c7d3df; margin-top:8px;}
        .v59-base {font-size:1.35rem; font-weight:800; color:#f5f7fb; margin-top:4px;}
        .v59-buy-pill {display:inline-block; padding:8px 18px; margin-top:14px; border-radius:8px; background:#18e991; color:#062419; font-weight:900; font-size:.88rem;}
        .v59-reason {display:flex; gap:10px; margin:10px 0; align-items:flex-start; color:#f0f4f8;}
        .v59-check,.v59-off {width:24px; height:24px; flex:0 0 24px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-weight:900; margin-top:1px;}
        .v59-check {background:#19e894; color:#052b1e;}
        .v59-off {border:1.5px solid #718397; color:#718397;}
        .v59-reason b {display:block; font-size:.95rem;}
        .v59-reason small {display:block; color:#b8c6d4; margin-top:1px;}
        .v59-q {display:inline-flex; align-items:center; justify-content:center; width:17px; height:17px; border:1px solid #57c8ff; border-radius:50%; color:#57c8ff; font-size:.68rem; font-weight:800; margin-left:5px; vertical-align:2px; cursor:help;}
        .v59-cards {display:grid; grid-template-columns:repeat(5,1fr); gap:10px; margin-top:10px;}
        .v59-card {border:1px solid #29506b; border-radius:11px; padding:13px 15px; background:linear-gradient(180deg,#092337,#081a2b); min-height:110px;}
        .v59-card-title {font-size:.82rem; color:#eaf1f7; font-weight:800;}
        .v59-card-value {font-size:1.45rem; color:#f3f7fb; font-weight:900; margin-top:5px;}
        .v59-card-value.good {color:#24e894;}
        .v59-card-sub {font-size:.80rem; color:#c1ccd8; margin-top:5px; line-height:1.35;}
        .v59-badge {display:inline-block; border-radius:999px; padding:3px 13px; font-size:.78rem; font-weight:900; margin-top:4px;}
        .v59-badge.active {background:#24e894; color:#05281b;}
        .v59-badge.inactive {background:#26384b; color:#dce7ef; border:1px solid #64778a;}
        .v59-pills {display:flex; flex-wrap:wrap; gap:8px; margin:12px 0 10px 0;}
        .v59-pill {padding:8px 22px; border-radius:8px; border:1px solid #294d67; background:#091d2e; color:#dce6ee; font-size:.86rem;}
        .v59-pill.active {background:#129cf3; color:white; border-color:#129cf3; font-weight:800;}
        .v59-info {display:flex; gap:14px; align-items:flex-start; border:1px solid #168fea; border-radius:10px; background:linear-gradient(90deg,#082e50,#07335c); padding:13px 16px; margin-bottom:10px;}
        .v59-info-icon {width:26px; height:26px; flex:0 0 26px; border-radius:50%; background:#4fb9ff; color:#06233a; display:flex; align-items:center; justify-content:center; font-weight:900;}
        .v59-info-title {font-weight:900; color:#eef7ff; margin-bottom:3px;}
        .v59-info-text {font-size:.84rem; color:#d5e4f0; line-height:1.45;}
        .v59-explain-grid {display:grid; grid-template-columns:repeat(4,1fr); gap:10px; margin-bottom:10px;}
        .v59-explain {border:1px solid #264b65; border-radius:10px; padding:13px 14px; background:#091d2e; min-height:170px;}
        .v59-explain h4 {margin:0 0 8px 0; color:#f2f7fb; font-size:.92rem;}
        .v59-explain p {margin:0 0 7px 0; color:#c7d3de; font-size:.80rem; line-height:1.42;}
        .v59-affects,.v59-context {display:inline-block; border-radius:999px; padding:3px 11px; font-size:.72rem; font-weight:900; margin:3px 0 6px 0;}
        .v59-affects {background:#22e894; color:#05291c;}
        .v59-context {background:#26394b; color:#e0e8ef; border:1px solid #5a6e82;}
        @media (max-width:1100px) {
            .v59-hero {grid-template-columns:1fr;}
            .v59-hero > div + div {border-left:0; border-top:1px solid rgba(69,216,196,.30);}
            .v59-cards {grid-template-columns:repeat(2,1fr);}
            .v59-explain-grid {grid-template-columns:repeat(2,1fr);}
        }
        @media (max-width:700px) {
            .v59-cards,.v59-explain-grid {grid-template-columns:1fr;}
            .v59-big {font-size:2.8rem;} .v59-mult {font-size:2.6rem;}
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # Human-readable reason lines for the top hero card.
    halving_reason_icon = "✓" if current_halving_accumulation_zone else "○"
    halving_reason_cls = "v59-check" if current_halving_accumulation_zone else "v59-off"
    halving_reason_title = "Halving Accumulation Zone active" if current_halving_accumulation_zone else "Halving Accumulation Zone inactive"
    halving_reason_sub = (
        "Context only — no sizing floor"
        if current_halving_accumulation_zone else "Context only — no sizing change"
    )
    bottom_reason_icon = "✓" if current_challenger_zone else "○"
    bottom_reason_cls = "v59-check" if current_challenger_zone else "v59-off"
    bottom_reason_title = "Exceptional Bottom Zone active" if current_challenger_zone else "Exceptional Bottom Zone: Not active"
    bottom_reason_sub = (
        current_challenger_event if current_challenger_event != "NONE"
        else ("Zone active; no new staged event this week" if current_challenger_zone else "No additional 3× / 4× event this week")
    )
    btc_price_main = "n/a" if not np.isfinite(current_price_aud) else f"A${current_price_aud:,.0f}"
    btc_price_sub = f"US${current_price_usd:,.0f}" if np.isfinite(current_price_usd) else ""
    halving_badge_cls = "active" if current_halving_accumulation_zone else "inactive"
    halving_badge_text = "ACTIVE" if current_halving_accumulation_zone else "INACTIVE"
    bottom_badge_cls = "active" if current_challenger_zone else "inactive"
    bottom_badge_text = "ACTIVE" if current_challenger_zone else "Not Active"

    st.markdown(
        f"""
        <div class="v59-wrap">
          <div class="v59-hero">
            <div>
              <div class="v59-title">🛒 &nbsp; Recommended DCA This Week <span class="v59-q" title="This week's research-challenger buy amount. Base weekly allowance × effective V5.9 multiplier, capped by remaining capital. No automatic all-in.">?</span></div>
              <div class="v59-big">{purchase_status}</div>
              <span class="v59-buy-pill {purchase_pill_class}">{purchase_pill}</span>
              <span class="v59-sub" style="margin-left:10px;">{purchase_sub}</span>
            </div>
            <div>
              <div class="v59-title">Effective Risk Multiplier <span class="v59-q" title="Risk-band multiplier including a qualifying staged bottom event. A purchase still requires verified deployable cash.">?</span></div>
              <div class="v59-mult">{challenger_weight:.2f}×</div>
              <div class="v59-sub"><b>Base Monday Allowance</b></div>
              <div class="v59-base">{allowance_display}</div>
              <div class="v59-sub">{"Deployable capital unavailable until portfolio verification" if not portfolio_verified else f"Deployable A$ {deployable_before_review:,.0f} ÷ {weeks_remaining:.1f} weeks to review ({target_deployment_date:%d/%m/%Y}); preserved A$ {preserved_capital_aud:,.0f}"}</div>
            </div>
            <div>
              <div class="v59-title">Reason for This Week's Amount <span class="v59-q" title="Base Monday allowance × active risk-band multiplier, bounded by verified deployable cash and remaining capital. The active curve determines the zero-buy band.">?</span></div>
              <div class="v59-reason"><span class="{halving_reason_cls}">{halving_reason_icon}</span><div><b>{halving_reason_title}</b><small>{halving_reason_sub}</small></div></div>
              <div class="v59-reason"><span class="v59-off">i</span><div><b>{purchase_reason_title}</b><small>{purchase_reason_sub}</small></div></div>
              <div class="v59-reason"><span class="v59-check">✓</span><div><b>R2 valuation risk: {risk_label.title()}</b><small>Valuation display {_display_txt} • R2 sizing score {current_risk:.3f} → {risk_weight:.2f}× risk multiplier</small></div></div>
              <div class="v59-reason"><span class="{bottom_reason_cls}">{bottom_reason_icon}</span><div><b>{bottom_reason_title}</b><small>{bottom_reason_sub}</small></div></div>
            </div>
          </div>

          <div class="v59-cards">
            <div class="v59-card">
              <div class="v59-card-title">BTC Price <span class="v59-q" title="Live BTC/AUD spot quote when available. R2 valuation uses closed historical data.">?</span></div>
              <div class="v59-card-value">{btc_price_main}</div>
              <div class="v59-card-sub">({btc_price_sub})</div>
            </div>
            <div class="v59-card">
              <div class="v59-card-title">R2 Valuation Risk <span class="v59-q" title="Frozen causal walk-forward Power-Law sizing score. Lower risk means a larger DCA multiplier.">?</span></div>
              <div class="v59-card-value good">{risk_label.title()}</div>
              <div class="v59-card-sub">R2 Multiplier: <b style="color:#24e894">{risk_weight:.2f}×</b></div>
            </div>
            <div class="v59-card">
              <div class="v59-card-title">Halving Accumulation Zone <span class="v59-q" title="Causal timing context from day +800 to +1000 after the prior halving. It does not alter this week's amount.">?</span></div>
              <span class="v59-badge {halving_badge_cls}">{halving_badge_text}</span>
              <div class="v59-card-sub">Day +{current_halving_clock_days} (in +{HALVING_ACCUMULATION_START_DAY}–+{HALVING_ACCUMULATION_END_DAY} range)<br>Context only — no sizing adjustment</div>
            </div>
            <div class="v59-card">
              <div class="v59-card-title">Exceptional Bottom Zone <span class="v59-q" title="Independent capitulation/confluence layer. Only a new staged event changes sizing: 3× initial, 4× deeper capitulation, 3× recovery.">?</span></div>
              <span class="v59-badge {bottom_badge_cls}">{bottom_badge_text}</span>
              <div class="v59-card-sub">{current_challenger_votes}/3 confirming categories<br>{'Event: ' + current_challenger_event if current_challenger_event != 'NONE' else 'No 3× / 4× event this week'}</div>
            </div>
            <div class="v59-card">
              <div class="v59-card-title">Remaining Capital <span class="v59-q" title="Base allowance = (remaining capital − protected post-review reserve) ÷ weeks to strategy review.">?</span></div>
              <div class="v59-card-value">{remaining_display}</div>
              <div class="v59-card-sub">{"Portfolio verification required" if not portfolio_verified else f"~{weeks_remaining:.0f} weeks to review<br>A${preserved_capital_aud:,.0f} protected after {target_deployment_date.strftime('%d %b %Y')}"}</div>
            </div>
          </div>

          <div class="v59-pills">
            <span class="v59-pill active">Key Information</span>
            <span class="v59-pill">Valuation (R2)</span>
            <span class="v59-pill">Halving Cycle</span>
            <span class="v59-pill">Exceptional Bottom Zone</span>
            <span class="v59-pill">Opportunity &amp; Context</span>
            <span class="v59-pill">FAQs</span>
          </div>

          <div class="v59-info">
            <span class="v59-info-icon">i</span>
            <div><div class="v59-info-title">How this week's amount is calculated</div>
            <div class="v59-info-text">Ordinary Monday DCA = Base Monday allowance × the selected risk-band multiplier, bounded by verified deployable cash and remaining deployment capital. The active risk curve determines the zero-buy threshold. Halving timing and Opportunity Rarity are context only. A qualifying Exceptional Bottom stage may increase the multiplier, but cannot bypass the no-buy threshold or verified-cash limit.</div></div>
          </div>

          <div class="v59-explain-grid">
            <div class="v59-explain"><h4>📈 R2 Valuation Risk <span class="v59-q" title="The causal walk-forward Power-Law score is the base sizing engine in V5.9.">?</span></h4><p>Compares BTC with the causal walk-forward Power-Law valuation and determines the base DCA multiplier.</p><span class="v59-affects">Affects buy amount</span><p>Lower risk = larger base multiplier.<br>Higher risk = smaller base multiplier.</p></div>
            <div class="v59-explain"><h4>📅 Halving Accumulation Zone <span class="v59-q" title="Broad research timing zone designed to avoid over-fitting to an exact −500-day date.">?</span></h4><p>Active approximately day +{HALVING_ACCUMULATION_START_DAY}–+{HALVING_ACCUMULATION_END_DAY} after the previous halving.</p><span class="v59-context">Context only</span><p>Does not independently change the buy amount.</p></div>
            <div class="v59-explain"><h4>⚠️ Exceptional Bottom Zone <span class="v59-q" title="Requires deep valuation, low trailing price position and multiple independent stress categories.">?</span></h4><p>Identifies exceptional capitulation using independent categories. A new event can override ordinary sizing with 3× initial, 4× deeper, or 3× recovery.</p><span class="v59-affects">Affects buy amount</span><p>No new staged event = no additional override.</p></div>
            <div class="v59-explain"><h4>📊 Opportunity Rarity <span class="v59-q" title="Cycle-based context. It does not modify DCA sizing in V5.9.">?</span></h4><p>Shows how unusual this week's R2 risk is versus comparable periods in this halving cycle and previous cycles.</p><span class="v59-context">Context only</span><p>Helps interpret the opportunity; does not change this week's amount.</p></div>
          </div>
          <div class="v59-explain-grid" style="grid-template-columns:repeat(3,1fr);">
            <div class="v59-explain" style="min-height:130px"><h4>🗓️ Halving Cycle ±500 Day Markers <span class="v59-q" title="Original 500/500 theory dates remain visible as a reference, but do not automatically buy or sell.">?</span></h4><p>Shows the theoretical −500-day BUY and +500-day SELL dates based on the next estimated halving.</p><span class="v59-context">Context only</span><p>Informational only. No automatic buy or sell.</p></div>
            <div class="v59-explain" style="min-height:130px"><h4>📊 Historical Weekly Risk Distribution <span class="v59-q" title="Descriptive historical context, not cycle-adjusted sizing.">?</span></h4><p>Shows how this week's R2 risk compares with historical weeks.</p><span class="v59-context">Context only</span><p>Does not change the buy amount.</p></div>
            <div class="v59-explain" style="min-height:130px"><h4>ℹ️ Other Indicators <span class="v59-q" title="MVRV, Mayer, RSI, trend and Bull Age are shown for context and research visibility.">?</span></h4><p>MVRV, Mayer, RSI, weekly trend and Bull Age provide additional context.</p><span class="v59-context">Context only</span><p>Do not independently change the V5.9 buy amount.</p></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


    st.info(
        f"R2 sizing score {current_risk:.3f} selects a {risk_weight:.2f}× risk-band "
        f"multiplier. The effective research multiplier is {challenger_weight:.2f}×. "
        f"The cash recommendation is {purchase_status}; portfolio verification "
        "and deployable cash determine whether a purchase can be made. The "
        "continuous valuation display is separate from the R2 sizing score."
    )
    with st.expander("Aggressive risk-band DCA — research preview, NOT the live buy", expanded=False):
        _preview_amount = _aggressive_preview["candidate_buy_aud"] if portfolio_verified else None
        _preview_text = (
            f"A${_preview_amount:,.0f}" if _preview_amount is not None
            else ("BLOCKED: portfolio not verified" if not portfolio_verified else "BLOCKED: dated risk observation is stale or future-dated")
        )
        _preview_cols = st.columns(3)
        _preview_cols[0].metric("Live ordinary multiplier", f"{paced_risk_weight:.2f}×")
        _preview_cols[1].metric("Aggressive research multiplier", f"{_aggressive_preview['candidate_multiplier']:.2f}×")
        _preview_cols[2].metric("Hypothetical weekly allocation", _preview_text)
        st.caption(
            f"R2 SIZING risk {current_risk:.3f}; observation date {_sizing_observation_date}; "
            f"age {_sizing_observation_age_days} days. Candidate multiplier {_aggressive_preview['candidate_multiplier']:.2f}×. "
            "The preview uses the current research risk-band schedule; risk ≥0.40 maps to 0×. "
            "Illustrative amount is bounded by verified deployable cash and remaining "
            "capital, with no fixed weekly percentage cap. A recent observation does NOT prove provider timestamp "
            "provenance or ETF tradeability. No live sizing, portfolio, Streamlit hero "
            "recommendation, or ntfy execution is changed by this preview."
        )


    with st.expander("Aggressive 3× DCA — manual IBIT purchase readiness (opt-in)", expanded=False):
        st.caption(
            "Uses your saved Google/Streamlit portfolio ledger, actual closed R2 risk, "
            "and newly checked Stake cash/holdings/ask. NO broker order, portfolio write "
            "or ntfy message is ever sent from this panel. Production and the standard "
            "V5.9 recommendation are unchanged."
        )
        _confirmed_portfolio = (
            server_portfolio if isinstance(server_portfolio, dict) else {}
        )
        try:
            _fx_day = fx_today.index.max() if fx_today is not None and len(fx_today) else None
            _v59_snapshot = snapshot_from_scored(
                risk_today_df, now_utc=now_utc, params=params, fx_latest_date=_fx_day,
            )
            _same_signal = (
                _v59_snapshot["r2_sizing_risk"] is not None and
                abs(float(_v59_snapshot["r2_sizing_risk"]) - current_risk) <= 1e-8
            )
        except (ValueError, TypeError, KeyError, IndexError):
            _v59_snapshot = {"status": "BLOCKED_UNVERIFIED_RISK",
                             "risk_and_fx_fresh": False, "risk_signal_ready": False,
                             "ready_for_live_aggressive_orders": False}
            _same_signal = False
        _broker_cols = st.columns(3)
        _broker_cols[0].metric("Actual V5.9 sizing risk", f"{current_risk:.3f}")
        _broker_cols[1].metric("Research 3× band", f"{_aggressive_preview['candidate_multiplier']:.2f}×")
        _broker_cols[2].metric("Live market inputs", "FRESH" if _v59_snapshot.get("risk_and_fx_fresh") and _same_signal else "BLOCKED")
        if portfolio_storage_error or not _confirmed_portfolio.get("starting_capital_aud"):
            st.warning(
                "The saved Google/Streamlit portfolio could not be verified. "
                "The purchase planner remains blocked; no A$500,000 default is assumed."
            )
        elif not has_user_target:
            st.warning(
                "Select and save an explicit Strategy Review Date in the sidebar "
                "before using an aggressive buy planner; the autogenerated default "
                "date is not an investment instruction."
            )
        elif not _same_signal:
            st.warning("The independently checked closed R2 snapshot does not match the Streamlit sizing risk.")
        else:
            with st.form("v59_manual_stake_confirmation_form"):
                _cash_input = st.number_input(
                    "Stake available-to-trade AUD cash (not total account value)",
                    min_value=0.0, value=0.0, step=1000.0, format="%.2f",
                )
                _units_input = st.number_input(
                    "Actual ASX:IBIT whole shares shown by Stake",
                    min_value=0, value=0, step=1,
                )
                _ask_input = st.number_input(
                    "Fresh Stake ASX:IBIT ask price per share in AUD",
                    min_value=0.0, value=0.0, step=0.01, format="%.2f",
                )
                _fee_input = st.number_input(
                    "Expected Stake brokerage on this order (AUD)",
                    min_value=0.0, value=3.0, step=1.0, format="%.2f",
                )
                _broker_checked = st.checkbox(
                    "I have checked my Stake cash, IBIT holdings and live ask "
                    "against my account just now; they exclude pending orders."
                )
                _verify_pressed = st.form_submit_button("Verify and calculate manual order plan")
            _field_digest = broker_fields_fingerprint(
                ledger=_confirmed_portfolio, cash=float(_cash_input),
                ibit_units=int(_units_input), ibit_ask=float(_ask_input),
                brokerage_fee=float(_fee_input),
                protected_aud=float(preserved_capital_aud),
                target=target_deployment_date,
            )
            if _verify_pressed:
                st.session_state["v59_stake_manual_attestation"] = (
                    {"timestamp": now_utc.isoformat(), "hash": _field_digest}
                    if _broker_checked else None
                )
            _attestation = st.session_state.get("v59_stake_manual_attestation") or {}
            _verified_at = None
            if _attestation.get("hash") == _field_digest:
                try:
                    _verified_at = dt.datetime.fromisoformat(_attestation["timestamp"])
                except (TypeError, ValueError, KeyError):
                    _verified_at = None
            _plan = manual_ibit_plan(
                saved_portfolio=_confirmed_portfolio, risk_snapshot=_v59_snapshot,
                now_utc=now_utc, verified_at_utc=_verified_at,
                broker_cash_aud=float(_cash_input), broker_ibit_units=int(_units_input),
                broker_ask_aud=float(_ask_input),
                protected_cash_aud=float(preserved_capital_aud),
                review_date=target_deployment_date,
                brokerage_fee_aud=float(_fee_input),
                expected_fields_hash=_attestation.get("hash") if _verified_at else None,
            )
            if _plan["ready"]:
                st.success(
                    f"Manual IBIT plan only — BUY LIMIT (not MARKET): "
                    f"{int(_plan['indicative_whole_ibit_units']):,} whole shares, "
                    f"maximum limit A${_plan['maximum_buy_limit_price_aud']:,.2f} per share; "
                    f"worst-case cost including fee A${_plan['indicative_order_total_inc_fee_aud']:,.2f}. "
                    f"Risk {current_risk:.3f} → {_plan['multiplier']:.2f}×; "
                    f"verified spendable cash A${_plan['spendable_aud']:,.0f}. No order placed."
                )
                st.caption(
                    "This is an indicative manual BUY LIMIT plan, not an executable quote. "
                    "A market order could exceed verified available cash; never convert "
                    "this quantity into an uncapped MARKET order. Confirm the live Stake "
                    "ask, brokerage, pending orders, available cash and any ASX holiday "
                    "before entering a limit order yourself. If the ask rises above the "
                    "limit, the order might not fill. The 15-minute confirmation expires automatically."
                )
            else:
                st.warning("Not ready for a manual IBIT purchase: " + ", ".join(_plan["blockers"]))
                st.caption(
                    "No order proposal is issued until all current signals, "
                    "saved portfolio balances, cash, broker holdings, trading "
                    "session and field-confirmation checks pass."
                )

    a, b, c, d = st.columns(4)
    a.metric(
        "BTC Valuation Risk (context)",
        format_continuous_risk(current_display_risk, current_price_usd),
        valuation_risk_label,
        help=(
            "Display-only smooth Power Law valuation context; it does not set the DCA multiplier. "
            f"The separate R2 sizing score is {current_risk:.3f} and controls the DCA multiplier."
        ),
    )
    b.metric(
        "BTC Price",
        "n/a" if not np.isfinite(current_price_aud) else f"A${current_price_aud:,.0f}",
        help="Live BTC/AUD spot quote (60-second cache) when available; otherwise latest historical BTC/AUD. Risk uses closed historical data."
    )
    c.metric(
        "Opportunity Rarity", rarity["rarity_label"],
        help="Cycle-based context showing how unusual this week's R2 risk is versus comparable periods in the current and previous two halving cycles. Context only: it does NOT change this week's buy amount."
    )
    if opportunity["cycles_used"] >= 1:
        d.metric(
            "Better Entry Evidence",
            f"{opportunity['cycle_successes']} of {opportunity['cycles_used']} cycles",
            help=(
                "Number of comparable BTC cycles that later produced a materially lower Risk Score. "
                "Each of the current + previous two cycles contributes at most one independent analogue. "
                "This is limited historical evidence, not a precise probability."
            ),
        )
    else:
        d.metric("Better Entry Evidence", "n/a")

    st.caption(
        ("BTC price: live BTC/AUD spot quote" if price_is_live else "BTC price: latest historical BTC/AUD fallback")
        + f" • checked {now_utc.strftime('%d/%m/%y %H:%M UTC')}. "
        "The valuation Risk Score remains based on closed historical data."
    )

    st.subheader("Cycle / Bottom Intelligence — Research Context")
    q1, q2, q3, q4 = st.columns(4)
    q1.metric(
        "Exceptional Bottom Zone",
        "ACTIVE" if current_challenger_zone else "INACTIVE",
        current_challenger_event if current_challenger_event != "NONE" else f"{current_challenger_votes}/3 confirming categories",
        help=(
            "Research challenger. Requires deep causal Power-Law valuation, BTC in the lowest 20% of its trailing "
            "52-week range, and at least two additional strongly-stressed categories."
        ),
    )
    q2.metric(
        "Weekly Trend",
        "BULL CONFIRMED" if current_bull else "UNCONFIRMED / BEAR",
        help=(
            "Research proxy for your weekly yellow/bull transition: 3 consecutive weekly closes above "
            "the causal 50-week moving average. A 3-week break below resets the bull state."
        ),
    )
    q3.metric(
        "Bull Age",
        "n/a" if not np.isfinite(current_bull_age) else f"{int(current_bull_age)} weeks",
        help="Weeks since the current weekly bull confirmation. Research context only; no DCA adjustment.",
    )
    q4.metric(
        "Cycle Stage",
        current_cycle_stage,
        help="Display classification from bull age. It is not hard-coded into the R2 sizing curve.",
    )

    ma50_text = "n/a" if not np.isfinite(current_weekly_ma50) else f"US${current_weekly_ma50:,.0f}"
    ma200_text = "n/a" if not np.isfinite(current_weekly_ma200) else f"US${current_weekly_ma200:,.0f}"
    zone_text = "n/a" if not np.isfinite(current_bottom_zone) else f"{current_bottom_zone:.0f}/100"
    st.caption(
        f"Current bottom-zone evidence: {zone_text} • 50-week MA: {ma50_text} • 200-week MA: {ma200_text}. "
        "Exceptional Bottom Zone is a causal research signal, not a guarantee that the exact cycle low is in."
    )

    st.info(
        f"Frozen R2: display risk {current_research_display_risk:.3f}/0.400; raw sizing risk {current_risk:.3f}/1.000 → {risk_weight:.2f}×. "
        f"Three-Pillar Challenger today: {challenger_weight:.2f}×"
        + (f" ({current_challenger_event})" if current_challenger_event != "NONE" else " (no staged event this week)")
        + ". Production V5.8.2 and the R2 control are unchanged."
    )

    with st.expander("📅 Halving Cycle — key dates & ±500-day theory", expanded=False):
        current_halving = pd.Timestamp("2024-04-20")
        current_day = pd.Timestamp(now_utc.date())
        days_from_halving = int((current_day - current_halving).days)
        pre500 = current_halving - pd.Timedelta(days=500)
        post500 = current_halving + pd.Timedelta(days=500)
        zone_start_date = current_halving + pd.Timedelta(days=HALVING_ACCUMULATION_START_DAY)
        zone_end_date = current_halving + pd.Timedelta(days=HALVING_ACCUMULATION_END_DAY)

        st.caption(
            f"Research Halving Accumulation Zone: {zone_start_date.strftime('%d %b %Y')} to {zone_end_date.strftime('%d %b %Y')} "
            f"(day +{HALVING_ACCUMULATION_START_DAY} to +{HALVING_ACCUMULATION_END_DAY}); "
            f"currently {'ACTIVE' if current_halving_accumulation_zone else 'INACTIVE'}. "
            "The exact −500/+500 dates remain visible in the table below as the original theory reference. "
            "+500 is informational only and never triggers an automatic sale."
        )

        # Future-cycle planning markers. Bitcoin halvings occur at block-height milestones,
        # not fixed calendar dates, so these dates are intentionally approximate and should
        # be refreshed as the network approaches block 1,050,000.
        next_halving_est = pd.Timestamp("2028-04-13")
        next_pre500 = next_halving_est - pd.Timedelta(days=500)
        next_post500 = next_halving_est + pd.Timedelta(days=500)
        st.markdown("**Next halving cycle — approximate planning dates**")
        n1, n2, n3 = st.columns(3)
        n1.metric("Approx. −500 Accumulation Start", next_pre500.strftime("%d %b %Y"))
        n2.metric("Approx. 2028 Halving", next_halving_est.strftime("%d %b %Y"))
        n3.metric("Approx. +500 Marker", next_post500.strftime("%d %b %Y"))
        st.caption(
            "The next Bitcoin halving is currently estimated for roughly early-to-mid April 2028. "
            "The app uses 13 April 2028 as a planning estimate, giving approximate ±500-day markers. "
            "The actual halving date will move with block production speed."
        )

        st.markdown(
            "**Theory:** accumulate from about 500 days before a Bitcoin halving, hold through the halving, "
            "consider the period around 500 days after the halving as a historical take-profit zone, then wait "
            "for the next accumulation window. This panel is research context only and does not change R2 or "
            "trigger an automatic sale."
        )

        # Empirical timing check using only BTC prices available in the app. A broad ±900-day
        # window is used to locate the preceding bear-market low and the following cycle high.
        px_hist = df_today[["price"]].copy()
        px_hist.index = pd.to_datetime(px_hist.index).tz_localize(None) if getattr(pd.to_datetime(px_hist.index), "tz", None) is not None else pd.to_datetime(px_hist.index)
        px_hist["price"] = pd.to_numeric(px_hist["price"], errors="coerce")
        px_hist = px_hist.dropna(subset=["price"])
        cycle_rows = []
        for halving_date in [pd.Timestamp("2016-07-09"), pd.Timestamp("2020-05-11"), pd.Timestamp("2024-04-20")]:
            before = px_hist[(px_hist.index >= halving_date - pd.Timedelta(days=900)) & (px_hist.index <= halving_date)]
            after_end = min(halving_date + pd.Timedelta(days=900), current_day)
            after = px_hist[(px_hist.index >= halving_date) & (px_hist.index <= after_end)]
            if before.empty or after.empty:
                continue
            low_date = before["price"].idxmin()
            high_date = after["price"].idxmax()
            cycle_rows.append({
                "Halving": halving_date.strftime("%d %b %Y"),
                "Theory BUY (−500d)": (halving_date - pd.Timedelta(days=500)).strftime("%d %b %Y"),
                "Theory SELL (+500d)": (halving_date + pd.Timedelta(days=500)).strftime("%d %b %Y"),
                "Actual prior low": low_date.strftime("%d %b %Y"),
                "Low vs halving": f"{int((low_date-halving_date).days):+d} d",
                "Actual post-halving high": high_date.strftime("%d %b %Y"),
                "High vs halving": f"{int((high_date-halving_date).days):+d} d",
                "Status": "cycle-to-date" if halving_date.year == 2024 else "historical",
            })
        if cycle_rows:
            cycle_table = pd.DataFrame(cycle_rows)
            future_row = pd.DataFrame([{
                "Halving": "≈ " + next_halving_est.strftime("%d %b %Y"),
                "Theory BUY (−500d)": "≈ " + next_pre500.strftime("%d %b %Y"),
                "Theory SELL (+500d)": "≈ " + next_post500.strftime("%d %b %Y"),
                "Actual prior low": "future / unknown",
                "Low vs halving": "—",
                "Actual post-halving high": "future / unknown",
                "High vs halving": "—",
                "Status": "future estimate",
            }])
            cycle_table = pd.concat([cycle_table, future_row], ignore_index=True)
            st.dataframe(cycle_table, width="stretch", hide_index=True)
            st.caption(
                "Theory BUY and SELL dates are the simple −500/+500-day rule; they are shown explicitly for each cycle. "
                "The 2024 row is cycle-to-date and can change. The 2028 BUY/Halving/SELL dates are approximate planning dates; "
                "the actual halving occurs at a block-height milestone. "
                "Historical low/high searches use a broad ±900-day window so we can test whether the simple ±500-day "
                "idea roughly aligns with actual macro turning points rather than assuming it does."
            )

        st.warning(
            "Bitcoin has only a small number of independent halving cycles. Spot ETFs, institutional flows, "
            "market maturation and diminishing percentage returns may shift or weaken historical cycle timing. "
            "Do not treat ±500 days as a guaranteed bottom or top."
        )

    st.subheader("Power Law Risk Visibility")
    v1, v2, v3, v4 = st.columns(4)
    v1.metric(
        "R2 Sizing Risk",
        f"{current_risk:.3f}",
        help="Frozen bounded 0–1 R2 score used for DCA sizing. This may clamp at 0 or 1; the continuous valuation risk above does not.",
    )
    v2.metric(
        "Unclipped PL Position",
        "n/a" if not np.isfinite(unclipped_pl_position) else f"{unclipped_pl_position:.3f}",
        help=(
            "Same Power Law position before clamping. 0.000 is the Risk-0 boundary, "
            "1.000 is the Risk-1 boundary; negative values show how far below Risk 0 BTC sits."
        ),
    )
    v3.metric(
        "Price vs PL Fair Value",
        "n/a" if not np.isfinite(price_vs_pl_fair_pct) else f"{price_vs_pl_fair_pct:+.1f}%",
        help="Closed-data BTC price relative to the causal walk-forward Power Law fair value.",
    )
    v4.metric(
        boundary_depth_label,
        boundary_depth_text,
        help="Shows depth beyond a clamp boundary without increasing the DCA multiplier beyond its fixed cap.",
    )

    fair_text = "n/a" if not np.isfinite(current_pl_fair_usd) else f"US${current_pl_fair_usd:,.0f}"
    st.caption(
        f"Walk-forward PL fair value: {fair_text}. Risk 0 begins at about "
        f"{risk0_boundary_ratio * 100:.1f}% of fair value; Risk 1 begins at about "
        f"{risk1_boundary_ratio * 100:.1f}% of fair value. The R2 strategy is unchanged: "
        f"maximum DCA weight remains {interpolate(smart_dca_curve, 0.0):.2f}×."
    )

    if np.isfinite(current_pl_residual):
        view_min = min(-0.50, current_pl_residual - 0.08)
        view_max = max(0.50, current_pl_residual + 0.08)
        pl_fig = go.Figure()
        pl_fig.add_scatter(
            x=[current_pl_residual], y=["Current"], mode="markers+text",
            text=[f"Residual {current_pl_residual:+.3f}"], textposition="top center",
            marker={"size": 14},
            hovertemplate=(
                f"Current residual: {current_pl_residual:+.4f}<br>"
                f"Unclipped position: {unclipped_pl_position:+.3f}<br>"
                f"Price vs fair value: {price_vs_pl_fair_pct:+.1f}%<extra></extra>"
            ),
        )
        pl_fig.add_vline(x=pl_cheap_threshold, line_dash="dash", annotation_text="Risk 0 boundary")
        pl_fig.add_vline(x=0.0, line_dash="dot", annotation_text="PL fair value")
        pl_fig.add_vline(x=pl_expensive_threshold, line_dash="dash", annotation_text="Risk 1 boundary")
        pl_fig.update_layout(
            xaxis_title="Power Law residual (log10 price ÷ fair value)",
            yaxis_title="",
            yaxis={"showticklabels": False},
            xaxis={"range": [view_min, view_max]},
            height=230,
            margin=dict(l=20, r=20, t=45, b=45),
            showlegend=False,
        )
        apply_chart_crosshair(pl_fig)
        st.plotly_chart(pl_fig, width="stretch")
        st.caption(
            "This chart is visibility only. A displayed Risk of 0 can represent anything below the left boundary; "
            "the marker and unclipped position show how deep into that zone BTC actually is."
        )

    with st.expander("How the signals work", expanded=False):
        st.markdown(
            "**Risk Score = buy sizing.** The Smart DCA amount is determined by the BTC Risk Score "
            "using the fixed walk-forward-tested curve; the Risk Score itself is not cycle-adjusted.\n\n"
            "**Opportunity Rarity = cycle-based context.** It compares today's Risk Score with comparable "
            "periods in the current BTC halving cycle plus the previous two cycles.\n\n"
            "**Better Entry Evidence = cycle-based context.** It asks whether comparable cycle situations "
            "later produced a materially lower Risk Score.\n\n"
            "**Historical Weekly Risk Distribution = descriptive only.** It shows how often each Risk Score "
            "range occurred historically and is not cycle-adjusted.\n\n"
            "**Continuous Valuation Risk = visibility.** It is a smooth Power-Law-relative display score; "
            "0.000 is reserved for a zero BTC price. It does not replace the frozen R2 sizing score.\n\n"
            "**Exceptional Bottom Zone = challenger trigger.** Deep Power-Law valuation and a low trailing-year price "
            "position are mandatory; at least two independent confirming categories must also be strongly stressed.\n\n"
            "**Staged deployment = 3x / 4x / 3x.** Initial exceptional entry uses 3x, each new ≥15% lower "
            "capitulation stage while confluence remains exceptional uses 4x, and a recent recovery confirmation uses 3x.\n\n"
            "**Bull Age / Cycle Stage = context.** They describe how long the current confirmed weekly bull trend "
            "has been active and do not alter sizing.\n\n"
            "**Halving Accumulation Zone = context only.** This is the broad causal day +600 to +1200 research window. "
            "It does not change ordinary sizing. The exact −500/+500 dates remain context markers and do not trigger a trade.\n\n"
            "Opportunity Rarity and Better Entry Evidence remain informational only. Bull Age remains context only. "
            "Only an explicit new Bottom Challenger staged event can raise the purchase above the paced weekly allowance."
        )

    with st.expander("Opportunity Rarity Guide", expanded=False):
        rarity_guide = pd.DataFrame([
            ["EXTREME", "≤ 5%", "Exceptionally rare low-risk opportunity"],
            ["VERY HIGH", "> 5–10%", "Very rare opportunity"],
            ["HIGH", "> 10–20%", "Rare / attractive opportunity"],
            ["ABOVE AVERAGE", "> 20–35%", "Better than usual"],
            ["NORMAL", "> 35–60%", "Fairly typical opportunity"],
            ["COMMON", "> 60%", "This risk level or lower occurs frequently"],
        ], columns=["Opportunity Rarity", "Historical frequency", "Interpretation"])
        rarity_guide["Current"] = rarity_guide["Opportunity Rarity"].apply(
            lambda x: "← CURRENT" if x == rarity["rarity_label"] else ""
        )
        st.dataframe(rarity_guide, width="stretch", hide_index=True)
        st.caption(
            "V5.9 R2 uses Opportunity Rarity for context only. It does not increase or reduce the recommended buy."
        )

    st.subheader("R2 Control vs Three-Pillar Challenger — audit view")
    y1, y2 = st.columns(2)
    y1.metric("Frozen R2 Buy", f"A${recommended_buy:,.0f}" if portfolio_verified else "BLOCKED", help=f"Raw R2 {risk_weight:.2f}×; runway-guarded to {paced_risk_weight:.2f}×")
    y2.metric(
        "Three-Pillar Buy", f"A${challenger_recommended_buy:,.0f}" if portfolio_verified else "BLOCKED",
        delta=(f"A${challenger_recommended_buy-recommended_buy:+,.0f} vs R2" if portfolio_verified and challenger_recommended_buy != recommended_buy else ("same as R2" if portfolio_verified else None)),
        help=f"{challenger_weight:.2f}× normal weekly allowance; halving context does not size, staged bottom events may override"
    )

    if portfolio_verified:
        st.markdown("**ASX:IBIT equivalent — Three-Pillar recommendation**")
        show_ibit_dca_equivalent(challenger_recommended_buy, label="Three-Pillar DCA")
        show_btc_ibit_comparison()
        with st.expander("Frozen R2 equivalent in ASX:IBIT"):
            show_ibit_dca_equivalent(recommended_buy, label="Frozen R2 DCA")
    else:
        st.warning("ASX:IBIT quantities and AUD purchase estimates are withheld until the portfolio is verified.")

    x1, x2, x3 = st.columns(3)
    x1.metric("Normal Monday DCA", f"A${normal_weekly_allowance:,.0f}", help="Deployable capital divided by weeks to the Strategy Review Date")
    x2.metric("Capital Remaining After Challenger Buy", f"A${remaining_after:,.0f}")
    x3.metric("Already Deployed", f"A${deployed:,.0f}")

    pos_text = "n/a" if not np.isfinite(current_challenger_price_position) else f"{current_challenger_price_position*100:.1f}%"
    st.caption(
        f"Halving Accumulation Zone: {'ACTIVE' if current_halving_accumulation_zone else 'inactive'} • "
        f"day +{current_halving_clock_days} since 20 Apr 2024 • research floor "
        f"{HALVING_ACCUMULATION_FLOOR_MULT:.2f}× when day +{HALVING_ACCUMULATION_START_DAY} to +{HALVING_ACCUMULATION_END_DAY}. "
        "The exact ±500 rule remains visible below as historical context; +500 does not trigger an automatic sale."
    )
    st.caption(
        f"Bottom Challenger: {'EXCEPTIONAL ZONE ACTIVE' if current_challenger_zone else 'no exceptional zone'} • "
        f"confirming categories {current_challenger_votes}/3 • trailing-year price position {pos_text}. "
        "No fixed reserve and no automatic all-in."
    )

    st.subheader("Historical Weekly Risk Distribution")
    # Option 1: transform the chart only. Raw R2 risk remains authoritative for
    # sizing, multiplier selection, backtests and every stop-buy safety gate.
    # The square-root display scale spreads low-end observations over 0.00–0.40
    # and deliberately omits display bands above 0.40.
    _raw_values = pd.to_numeric(rarity_source, errors="coerce").dropna()
    _raw_values = _raw_values[_raw_values.between(0.0, 1.0)]
    _display_values = display_research_risk_series(_raw_values)
    _display_edges = [0.00, 0.01, 0.02, 0.05, 0.10, 0.20, 0.30, 0.40]
    # Invert the display transform at each bucket boundary so multiplier labels
    # still reflect the true raw-risk ladder, not the transformed display value.
    _raw_lower_edges = [(_edge / 0.40) ** 2 for _edge in _display_edges[:-1]]
    _display_rows = []
    for _i, (_lower, _upper) in enumerate(zip(_display_edges[:-1], _display_edges[1:])):
        _mask = (
            (_display_values >= _lower) & (_display_values <= _upper)
            if _i == len(_display_edges) - 2
            else ((_display_values >= _lower) & (_display_values < _upper))
        )
        _weeks = int(_mask.sum())
        _display_rows.append({
            "Risk range": f"{_lower:.2f}–{_upper:.2f}",
            "Weeks": _weeks,
            "Percent": 100.0 * _weeks / len(_display_values) if len(_display_values) else 0.0,
        })
    occurrence = pd.DataFrame(_display_rows)
    _chart_labels, _chart_multipliers = risk_ladder_chart_labels(
        occurrence["Risk range"].tolist(), _raw_lower_edges,
        active_smart_dca_curve,
    )
    fig_occurrence = go.Figure()
    _cur_idx = min(len(_display_edges) - 2, int(np.searchsorted(
        _display_edges[1:], current_research_display_risk, side="right"
    )))
    _bar_colors = [
        "#F7931A" if i == _cur_idx else "#83C9FF" for i in range(len(occurrence))
    ]
    _chart_custom = occurrence[["Weeks"]].copy()
    _chart_custom["Buy multiplier"] = _chart_multipliers
    fig_occurrence.add_bar(
        x=_chart_labels,
        y=occurrence["Percent"],
        marker_color=_bar_colors,
        customdata=_chart_custom.to_numpy(),
        hovertemplate=(
            "Displayed BTC risk %{x}<br>%{y:.1f}% of weekly observations"
            "<br>%{customdata[0]} weeks"
            "<br>Raw-risk buy multiplier: %{customdata[1]}×"
            "<extra></extra>"
        ),
    )
    fig_occurrence.update_layout(
        xaxis_title="Displayed BTC Risk Range (0.00–0.40)",
        yaxis_title="Historical Weekly Frequency (%)",
        margin=dict(l=20, r=20, t=20, b=20),
        height=380,
    )
    apply_chart_crosshair(fig_occurrence)
    st.plotly_chart(fig_occurrence, width="stretch")
    st.caption(
        f"Current display risk {current_research_display_risk:.3f}/0.400 (orange bar); "
        f"underlying raw R2 sizing risk is {current_risk:.3f}/1.000. "
        "The nonlinear chart is presentation-only: raw risk still selects the "
        "V5.9 DCA multiplier and stop-buy protection. Multiplier labels are mapped "
        "back to raw-risk thresholds. All valid historical weeks are retained."
    )

    # Side-by-side diagnostic: active tail-stretched Research sizing score
    # versus the legacy clipped linear score that caused the broad 0.00 bucket.
    _candidate_col = "power_law_risk_calculated"
    if _candidate_col in valid_today.columns:
        if isinstance(valid_today.index, pd.DatetimeIndex):
            _candidate_weekly = _model.completed_weekly_last(
                valid_today[_candidate_col], as_of=valid_today.index[-1]
            )
        elif "date" in valid_today.columns:
            _candidate_weekly = (
                valid_today.set_index("date")[_candidate_col]
                .resample("W-MON").last().dropna()
            )
        else:
            _candidate_weekly = valid_today[_candidate_col].dropna()
        # Compare only weeks where both active and candidate scores exist.
        # This keeps percentages on an identical denominator.
        _matched_weekly = pd.concat(
            [
                rarity_source.rename("active"),
                _candidate_weekly.rename("candidate"),
            ],
            axis=1,
        ).dropna()
        _active_matched_occurrence = risk_occurrence_table(_matched_weekly["active"])
        _candidate_occurrence = risk_occurrence_table(_matched_weekly["candidate"])
        _candidate_compare = _active_matched_occurrence[[
            "Risk range", "Weeks", "Percent"
        ]].merge(
            _candidate_occurrence.rename(columns={
                "Weeks": "Candidate weeks", "Percent": "Candidate percent"
            }),
            on="Risk range",
            how="left",
        )
        st.subheader("Risk Distribution — Active Research vs Legacy Linear")
        st.caption(
            "Active sizing now uses the validated tail-stretched walk-forward residual map. "
            "The legacy linear score is shown only to explain the previously broad zero-risk bucket; "
            "it does not drive the Research DCA multiplier."
        )
        _compare_fig = go.Figure()
        _compare_fig.add_bar(
            x=_candidate_compare["Risk range"],
            y=_candidate_compare["Percent"],
            name="Active tail-stretched Research",
        )
        _compare_fig.add_bar(
            x=_candidate_compare["Risk range"],
            y=_candidate_compare["Candidate percent"],
            name="Legacy linear diagnostic",
        )
        _compare_fig.update_layout(
            barmode="group",
            xaxis_title="BTC Risk Range",
            yaxis_title="Historical Weekly Frequency (%)",
            margin=dict(l=20, r=20, t=20, b=20),
            height=380,
        )
        apply_chart_crosshair(_compare_fig)
        st.plotly_chart(_compare_fig, width="stretch")
        st.dataframe(
            _candidate_compare.rename(columns={
                "Weeks": "Active weeks", "Percent": "Active percent"
            }),
            width="stretch",
            hide_index=True,
        )
        st.caption(
            "Both distributions use the same matched weekly observations and bucket boundaries. "
            "This change is confined to Research; Production sizing and live execution are unchanged. "
            "Prospective shadow validation remains required before any Production adoption."
        )

    with st.expander("Why does the risk score hit 0.000? — Power Law floor audit", expanded=False):
        _weekly_pl_residual = _model.completed_weekly_last(
            valid_today["power_law_residual"], as_of=valid_today.index[-1]
        )
        _floor_audit = power_law_floor_diagnostics(
            rarity_source, _weekly_pl_residual
        )
        if not _floor_audit.empty:
            st.dataframe(_floor_audit, width="stretch", hide_index=True)
            _zero_risk_residual = _model.RESEARCH_TAIL_RISK_KNOTS[0][0]
            _zero_risk_ratio = 10.0 ** _zero_risk_residual
            st.caption(
                f"The active tail-stretched Research mapping reaches zero risk only when "
                f"the walk-forward Power Law residual is ≤{_zero_risk_residual:.2f} "
                f"(BTC at or below {_zero_risk_ratio:.1%} of fair value). "
                "The −0.15 through −0.40 columns show week counts and percentages at "
                "progressively deeper valuation discounts. Zero is a score boundary, not "
                "zero market risk. Active-mapping mismatches should be zero; any non-zero "
                "count needs investigation. Production remains unchanged."
            )
        else:
            st.info("Not enough aligned weekly risk and Power Law residual observations for this audit.")

    with st.expander("Chance of a lower-risk entry — current + previous 2 cycles", expanded=False):
        if opportunity["samples"] >= 1:
            st.write(
                f"Independent cycle analogues: **{opportunity['cycles_used']}** "
                f"(evidence: **{opportunity['evidence_label']}**). "
                f"Each cycle contributes at most one closest match within about "
                f"±{opportunity['tolerance']:.3f} risk and a comparable cycle phase."
            )
            st.write(
                f"Materially-lower outcome occurred in **{opportunity['cycle_successes']} of "
                f"{opportunity['cycles_used']}** comparable cycle analogues."
            )
            if np.isfinite(opportunity["chance_any_lower"]):
                st.write(f"Any lower risk: **{100.0 * opportunity['chance_any_lower']:.0f}%**")
            if np.isfinite(opportunity["chance_materially_lower"]):
                st.write(
                    f"Materially lower risk (≤ {opportunity['material_threshold']:.3f}): "
                    f"**{opportunity['cycle_successes']} of {opportunity['cycles_used']} cycles**"
                )
            st.write(
                "Historical chance of reaching risk ≤0.05 / ≤0.02 / ≤0.01: "
                f"**{100.0 * opportunity['chance_le_005']:.0f}% / "
                f"{100.0 * opportunity['chance_le_002']:.0f}% / "
                f"{100.0 * opportunity['chance_le_001']:.0f}%**"
            )
            st.caption(
                "This uses at most one representative analogue per BTC cycle to avoid counting "
                "overlapping weeks as independent evidence. With only up to three cycles, treat "
                "the percentage as a historical decision-support rate, not a precise probability."
            )
        else:
            st.write("Not enough comparable historical observations for a useful estimate.")

    if current_risk <= 0.40:
        st.success(
            f"BTC valuation is {risk_label.lower()} and opportunity rarity is {rarity['rarity_label'].lower()}. "
            f"The fixed Smart DCA risk weight is {risk_weight:.2f}×. Opportunity Rarity is informational only."
        )
    elif current_risk >= 0.60:
        st.info(
            f"BTC valuation is {risk_label.lower()} and opportunity rarity is {rarity['rarity_label'].lower()}. "
            f"The model is preserving capital with a Risk Score weight of {risk_weight:.2f}×."
        )
    else:
        st.info(
            f"BTC valuation is neutral and opportunity rarity is {rarity['rarity_label'].lower()}. "
            f"The Risk Score allocation weight is {risk_weight:.2f}×."
        )

    with st.expander("How this amount is calculated", expanded=False):
        st.write(
            "Normal weekly allowance = (deployable reserve − protected capital) ÷ weeks remaining. "
            "The ordinary Risk Score multiplier follows the active 10× / 5× / 3× / 2× / 1.5× / 1× / 0× ladder. "
            "Only a newly confirmed, eligible Exceptional Bottom event may increase the separate research challenger amount; "
            "the Halving Accumulation Zone is context only. "
            "The ordinary amount is bounded by verified deployable reserve and remaining deployment capital; there is no fixed weekly percentage cap."
        )
        st.write(
            f"(A${remaining_capital_aud:,.0f} − A${preserved_capital_aud:,.0f} protected) ÷ {weeks_remaining:.1f} weeks "
            f"× {paced_risk_weight:.2f} effective ordinary multiplier "
            f"(raw risk weight {risk_weight:.2f}x) "
            f"= A${recommended_buy:,.0f}"
        )
        if np.isfinite(rarity["percentile"]):
            st.write(
                f"Historically, only about {rarity['percentile']:.1f}% of weekly observations "
                f"were at least as cheap as today's risk level. At that historical frequency, "
                f"a four-year cycle would contain roughly {rarity['expected_comparable_weeks_4y']:.0f} "
                "comparable-or-cheaper weekly observations."
            )
        st.caption(
            "This is a live capital-allocation rule, not a future-price forecast. "
            "It does not know future risk scores and does not retrospectively normalize future purchases. "
            "The experimental full-deployment gate can only open below risk 0.01 when enough historical "
            "analogues exist and the estimated chance of a materially better entry is low."
        )

# ================================================================
# My Portfolio
# ================================================================

elif mode == "My Portfolio":
    st.header("My Portfolio")
    st.caption(
        "Track direct BTC and the Australian iShares Bitcoin ETF (ASX: IBIT). "
        "IBIT entries are reported as BTC-equivalent exposure — ETF units are not direct ownership of bitcoin."
    )

    st.info(
        "Australian IBIT only: iShares Bitcoin ETF, ASX ticker IBIT, Australian domicile, "
        "ISIN AU0000424780. Default brokerage per ETF buy is A$3."
    )
    st.caption(
        "Portfolio entries are stored in the persistent server database and shared by Production and Research. "
        "Browser storage and CSV export remain available as recovery backups."
    )
    if portfolio_storage_error:
        st.error(f"Persistent portfolio storage is unavailable: {portfolio_storage_error}")

    portfolio_cols = [
        "Date",
        "Asset",
        "AUD Spent",
        "Brokerage / Fee AUD",
        "Units / BTC Received",
        "BTC AUD Price",
        "BTC Price (USD)",
        "BTC USD Quote Time UTC",
    ]

    saved_portfolio = shared_portfolio if isinstance(shared_portfolio, dict) else {}

    _broker_snapshot_candidate = render_broker_snapshot_editor(st, saved_portfolio)
    if _broker_snapshot_candidate is not None:
        _fresh_portfolio, _fresh_portfolio_error = load_portfolio()
        if _fresh_portfolio_error:
            st.error(f"Broker snapshot was not saved: {_fresh_portfolio_error}")
        else:
            try:
                _portfolio_with_snapshot = merge_broker_snapshot(
                    _fresh_portfolio, _broker_snapshot_candidate
                )
                _snapshot_saved, _snapshot_save_error = save_portfolio(_portfolio_with_snapshot)
                if _snapshot_saved:
                    st.success(
                        "Broker snapshot saved and storage-verified. Historical transactions were not changed."
                    )
                    st.rerun()
                else:
                    st.error(f"Broker snapshot was not saved: {_snapshot_save_error}")
            except (ValueError, TypeError, KeyError) as exc:
                st.error(f"Broker snapshot was not saved: {exc}")
    if saved_portfolio.get("sales"):
        st.info(
            "Sales are now recorded in Cycle Trading → My Portfolio. "
            "The historical purchase table and purchase-cost figures here describe "
            "lifetime BUY transactions; the exact NET IBIT/BTC holdings and "
            "net proceeds after recorded SELL trades are shown in Cycle Trading."
        )
    saved_rows = saved_portfolio.get("rows", [])

    # Reliable editing model:
    # keep one authoritative copy in Streamlit session state and submit all
    # portfolio edits as one transaction. st.form prevents data_editor from
    # triggering a rerun for every individual cell, which was the cause of
    # values sometimes needing to be entered more than once.
    if "portfolio_live_rows" not in st.session_state:
        st.session_state["portfolio_live_rows"] = (
            saved_rows if isinstance(saved_rows, list) else []
        )
    if "portfolio_live_starting_capital" not in st.session_state:
        st.session_state["portfolio_live_starting_capital"] = float(
            saved_portfolio.get("starting_capital_aud", 500000.0)
        )

    portfolio_df = (
        pd.DataFrame(st.session_state["portfolio_live_rows"])
        if st.session_state["portfolio_live_rows"]
        else pd.DataFrame(columns=portfolio_cols)
    )
    for col in portfolio_cols:
        if col not in portfolio_df.columns:
            portfolio_df[col] = "" if col in ("Date", "Asset") else 0.0
    portfolio_df = portfolio_df[portfolio_cols]

    uploaded_portfolio = st.file_uploader(
        "Load portfolio CSV (optional)", type=["csv"], key="portfolio_csv_upload"
    )
    if uploaded_portfolio is not None:
        upload_token = getattr(uploaded_portfolio, "file_id", None) or getattr(uploaded_portfolio, "name", "uploaded")
        if st.session_state.get("portfolio_last_upload_token") != upload_token:
            try:
                uploaded_df = pd.read_csv(uploaded_portfolio)
                for col in portfolio_cols:
                    if col not in uploaded_df.columns:
                        if col == "Asset":
                            uploaded_df[col] = "ASX:IBIT"
                        elif col == "Date":
                            uploaded_df[col] = ""
                        else:
                            uploaded_df[col] = 0.0
                portfolio_df = uploaded_df[portfolio_cols]
                st.session_state["portfolio_live_rows"] = portfolio_df.to_dict(orient="records")
                st.session_state["portfolio_last_upload_token"] = upload_token
            except Exception as exc:
                st.error(f"Could not read portfolio CSV: {exc}")

    saved_btc_usd_quote = st.session_state.get("portfolio_btc_usd_quote")
    if saved_btc_usd_quote is None and not portfolio_df.empty:
        saved_quote_rows = portfolio_df.copy()
        if "BTC Price (USD)" in saved_quote_rows:
            saved_quote_rows["BTC Price (USD)"] = pd.to_numeric(
                saved_quote_rows["BTC Price (USD)"], errors="coerce"
            )
            saved_quote_rows = saved_quote_rows.loc[
                saved_quote_rows["BTC Price (USD)"] > 0
            ]
        else:
            saved_quote_rows = pd.DataFrame()
        if not saved_quote_rows.empty:
            saved_quote_row = saved_quote_rows.iloc[0]
            saved_btc_usd_quote = {
                "price_usd": float(saved_quote_row["BTC Price (USD)"]),
                "captured_at_utc": str(saved_quote_row.get("BTC USD Quote Time UTC", "")),
                "provider": "CoinGecko spot API",
            }
    portfolio_display = apply_live_btc_usd_quote(portfolio_df, saved_btc_usd_quote)
    edited_portfolio, starting_portfolio_capital, portfolio_submit = render_purchase_editor(
        st, portfolio_display, portfolio_cols
    )
    if portfolio_submit:
        # Deliberately uncached: take one fresh spot snapshot at the save action.
        saved_btc_usd_quote = fetch_live_btc_usd_quote()
        st.session_state["portfolio_btc_usd_quote"] = saved_btc_usd_quote
        if saved_btc_usd_quote is None:
            st.warning("Live BTC/USD quote unavailable at save time; the USD reference is left blank.")

    clean = apply_live_btc_usd_quote(edited_portfolio, saved_btc_usd_quote)
    if portfolio_submit and saved_btc_usd_quote is None:
        clean["BTC Price (USD)"] = np.nan
        clean["BTC USD Quote Time UTC"] = ""
    for col in ["AUD Spent", "Brokerage / Fee AUD", "Units / BTC Received", "BTC AUD Price"]:
        clean[col] = pd.to_numeric(clean[col], errors="coerce").fillna(0.0)

    # Parse the submitted/current editor rows independently from the editor's
    # pre-submit snapshot. This keeps Calculated Transactions in sync immediately
    # after a user saves changed or newly added purchase dates.
    clean["_purchase_date"] = clean["Date"].apply(
        lambda value: pd.Timestamp(parse_portfolio_date(value))
        if parse_portfolio_date(value) is not None else pd.NaT
    )

    # Automatically populate BTC/AUD for ASX:IBIT rows from the same BTC + FX data
    # used elsewhere in the app. This avoids manual BTC price entry.
    ibit_dates = clean.loc[
        clean["Asset"].eq("ASX:IBIT") & clean["_purchase_date"].notna(),
        "_purchase_date"
    ]
    if not ibit_dates.empty:
        lookup_start = ibit_dates.min().date() - dt.timedelta(days=7)
        lookup_end = max(ibit_dates.max().date(), dt.date.today())
        try:
            btc_lookup = fetch_btc_history(lookup_start, lookup_end)
            fx_lookup = fetch_aud_usd_rates(lookup_start, lookup_end)
            if btc_lookup is not None and not btc_lookup.empty and fx_lookup is not None and not fx_lookup.empty:
                lookup = btc_lookup[["price"]].copy()

                # Normalize both BTC and FX lookup keys to timezone-naive midnight
                # Timestamps. This avoids comparing UTC DatetimeIndex values with
                # plain Python date objects.
                lookup_dates = pd.to_datetime(lookup.index, utc=True).tz_convert(None).normalize()
                lookup["lookup_date"] = lookup_dates

                fx_series = pd.Series(fx_lookup, dtype=float)
                fx_series.index = (
                    pd.to_datetime(fx_series.index, utc=True)
                    .tz_convert(None)
                    .normalize()
                )

                fx_aligned = fx_series.reindex(
                    pd.DatetimeIndex(lookup["lookup_date"]),
                    method="ffill"
                )
                if fx_aligned.isna().any():
                    fx_aligned = fx_aligned.bfill()
                lookup["usd_per_aud"] = fx_aligned.to_numpy()
                lookup["btc_aud_auto"] = lookup["price"] / lookup["usd_per_aud"]

                daily_btc_aud = (
                    lookup.dropna(subset=["btc_aud_auto"])
                    .groupby("lookup_date")["btc_aud_auto"]
                    .last()
                    .sort_index()
                )

                for row_idx in clean.index[clean["Asset"].eq("ASX:IBIT")]:
                    pd_date = clean.at[row_idx, "_purchase_date"]
                    if pd.isna(pd_date):
                        continue

                    d = pd.Timestamp(pd_date).tz_localize(None).normalize()

                    if d in daily_btc_aud.index:
                        clean.at[row_idx, "BTC AUD Price"] = float(daily_btc_aud.loc[d])
                    else:
                        prior = daily_btc_aud.loc[:d]
                        if not prior.empty:
                            clean.at[row_idx, "BTC AUD Price"] = float(prior.iloc[-1])
        except Exception as exc:
            st.warning(f"Could not automatically load BTC/AUD for one or more purchases: {exc}")

    # Calculate BTC-equivalent exposure per transaction.
    #
    # ASX:IBIT:
    #   trade value excluding brokerage / BTC-AUD price on transaction date
    # This is the economic BTC-equivalent represented by the AUD value committed to the ETF.
    # It is deliberately labelled equivalent exposure, not direct BTC ownership.
    #
    # Direct BTC:
    #   uses the actual BTC received entered by the user.
    clean["BTC Equivalent"] = 0.0
    ibit_mask = clean["Asset"].eq("ASX:IBIT")
    direct_mask = clean["Asset"].eq("Direct BTC")

    # Treat "AUD Spent" as the ETF trade consideration excluding brokerage.
    valid_ibit = ibit_mask & (clean["BTC AUD Price"] > 0)
    clean.loc[valid_ibit, "BTC Equivalent"] = (
        clean.loc[valid_ibit, "AUD Spent"] / clean.loc[valid_ibit, "BTC AUD Price"]
    )
    clean.loc[direct_mask, "BTC Equivalent"] = clean.loc[direct_mask, "Units / BTC Received"]

    # Useful audit fields for ETF buys.
    clean["ETF Unit Price AUD"] = np.nan
    valid_units = ibit_mask & (clean["Units / BTC Received"] > 0)
    clean.loc[valid_units, "ETF Unit Price AUD"] = (
        clean.loc[valid_units, "AUD Spent"] / clean.loc[valid_units, "Units / BTC Received"]
    )
    clean["BTC Eq / ETF Unit"] = np.nan
    valid_eq_unit = valid_units & (clean["BTC AUD Price"] > 0)
    clean.loc[valid_eq_unit, "BTC Eq / ETF Unit"] = (
        clean.loc[valid_eq_unit, "ETF Unit Price AUD"] /
        clean.loc[valid_eq_unit, "BTC AUD Price"]
    )

    total_trade_value = float(clean["AUD Spent"].sum())
    total_fees = float(clean["Brokerage / Fee AUD"].sum())
    total_cash_out = total_trade_value + total_fees
    total_btc_equivalent = float(clean["BTC Equivalent"].sum())
    direct_btc = float(clean.loc[direct_mask, "BTC Equivalent"].sum())
    ibit_btc_equivalent = float(clean.loc[ibit_mask, "BTC Equivalent"].sum())
    ibit_units = float(clean.loc[ibit_mask, "Units / BTC Received"].sum())
    capital_remaining = max(0.0, float(starting_portfolio_capital) - total_cash_out)
    avg_cost = total_cash_out / total_btc_equivalent if total_btc_equivalent > 0 else np.nan

    st.session_state["portfolio_starting_capital"] = float(starting_portfolio_capital)
    st.session_state["portfolio_capital_remaining"] = float(capital_remaining)

    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Total BTC Exposure", f"{total_btc_equivalent:.8f} BTC-eq")
    p2.metric("ASX:IBIT Units", f"{ibit_units:,.4f}")
    p3.metric("Capital Remaining", f"A${capital_remaining:,.0f}")
    p4.metric(
        "Average Cost",
        "n/a" if not np.isfinite(avg_cost) else f"A${avg_cost:,.0f}/BTC-eq"
    )

    q1, q2, q3, q4 = st.columns(4)
    q1.metric("IBIT BTC-equivalent", f"{ibit_btc_equivalent:.8f}")
    q2.metric("Direct BTC", f"{direct_btc:.8f}")
    q3.metric("Trade Value", f"A${total_trade_value:,.0f}")
    q4.metric("Brokerage / Fees", f"A${total_fees:,.2f}")

    # Read-only measurement of ACTUAL 2026 purchases; distinct from
    # historical 2016-start research strategy simulations. The cycle low is
    # provisional and editable, never inferred as a real-time perfect low.
    # References/metrics are session-only, NOT part of shared portfolio writes.
    st.subheader("2026 Cycle Entry Accuracy")
    st.caption(
        "Compare your BTC-equivalent weighted average purchase price with a "
        "provisional cycle bottom. This includes each purchase's brokerage and "
        "uses the purchase-date FX rate for USD comparisons. Your 2026 orders "
        "are loaded from My Portfolio; research-model trades are excluded."
    )
    st.caption(
        f"Working low supplied by you: **US${DEFAULT_REFERENCE_USD:,.0f} on "
        f"{DEFAULT_REFERENCE_DATE.strftime('%d %B %Y')}**. This is the "
        "lowest observed cycle price used for tracking so far, not proof "
        "that a future lower bottom cannot occur."
    )
    ref_left, ref_right = st.columns(2)
    with ref_left:
        portfolio_ref_currency = st.selectbox(
            "Cycle-bottom reference currency",
            options=["USD", "AUD"],
            index=0,
            key="portfolio_cycle_bottom_currency",
            help="The 30 June 2026 reference was quoted in USD; "
                 "portfolio purchases are recorded in AUD.",
        )
    with ref_right:
        portfolio_ref_price = st.number_input(
            f"Provisional 2026 BTC cycle bottom ({portfolio_ref_currency}/BTC)",
            min_value=1.0,
            value=(DEFAULT_REFERENCE_USD
                   if portfolio_ref_currency == "USD" else 58000.0),
            step=1000.0,
            format="%.2f",
            # New USD session key prevents an earlier unedited 58,000
            # widget state from overriding the corrected default.
            key=("portfolio_cycle_bottom_usd_20260630_57717"
                 if portfolio_ref_currency == "USD"
                 else "portfolio_cycle_bottom_aud"),
            help=("US$57,717 on 30 June 2026 is your provisional reference. "
                  "If AUD is selected, enter an independently determined "
                  "AUD/BTC bottom; USD and AUD prices are not interchangeable."),
        )
    if portfolio_ref_currency == "AUD":
        st.info(
            "The A$ reference is an editable placeholder. Enter the "
            "BTC/AUD price at the June 30 low (or another AUD low) "
            "rather than using the US$57,717 figure directly."
        )

    portfolio_entry_fx = None
    if portfolio_ref_currency == "USD":
        dated_2026 = clean.loc[
            clean["_purchase_date"].notna() &
            clean["_purchase_date"].ge(pd.Timestamp("2026-01-01")),
            "_purchase_date",
        ]
        if not dated_2026.empty:
            try:
                portfolio_entry_fx = fetch_aud_usd_rates(
                    dated_2026.min().date() - dt.timedelta(days=10),
                    max(dated_2026.max().date(), dt.date.today()),
                )
            except Exception as exc:
                st.warning(f"Could not look up historical AUD/USD rates: {exc}")

    portfolio_accuracy = calculate_portfolio_entry_error(
        clean,
        reference_price=portfolio_ref_price,
        reference_currency=portfolio_ref_currency,
        usd_per_aud=portfolio_entry_fx,
    )
    # The app populates five sample/starter purchases when there is no
    # actual saved ledger. Never advertise their execution error as REAL.
    portfolio_source_is_actual = bool(saved_rows) or bool(portfolio_submit) or bool(
        st.session_state.get("portfolio_last_upload_token")
        or st.session_state.get("portfolio_recovery_loaded")
    )
    if not portfolio_source_is_actual:
        portfolio_accuracy["weighted_average_in_reference_currency"] = None
        portfolio_accuracy["error_pct"] = None
        portfolio_accuracy["per_transaction_error_pct"] = [None] * len(clean)
        portfolio_accuracy["purchase_rows"] = 0
    avg_entry_ref = portfolio_accuracy["weighted_average_in_reference_currency"]
    entry_error_pct = portfolio_accuracy["error_pct"]
    acc1, acc2, acc3 = st.columns(3)
    acc1.metric(
        f"2026 weighted BTC entry ({portfolio_ref_currency})",
        "n/a" if avg_entry_ref is None
        else f"{portfolio_ref_currency} {avg_entry_ref:,.0f}/BTC-eq",
        help="Total amount invested including trade fees, converted using the "
             "FX rate on each purchase date if USD, divided by BTC-equivalent exposure.",
    )
    acc2.metric(
        "Average buy error vs cycle bottom",
        "n/a" if entry_error_pct is None else f"{entry_error_pct:+.2f}%",
        help="100 × (BTC-equivalent weighted average entry price / "
             "provisional reference bottom − 1). Negative means the "
             "reference is above your average entry; it is not clamped to zero.",
    )
    acc3.metric(
        "2026 purchases counted",
        f"{portfolio_accuracy['purchase_rows']}",
    )
    if entry_error_pct is not None:
        st.caption(
            ("Inside the 25% average-buy target." if entry_error_pct <= 25
             else "Above the 25% average-buy target.")
            + " This is a hindsight benchmark, not a guaranteed future bottom."
        )
    if not portfolio_source_is_actual:
        st.warning(
            "No saved or imported actual portfolio transactions were found. "
            "The built-in starter rows are examples and are NOT counted. "
            "Restore your saved portfolio or import your transaction CSV first."
        )
    elif portfolio_accuracy["issues"]:
        st.warning(
            "Execution error unavailable until all 2026 transactions have "
            "valid BTC-equivalent amounts and (for USD) purchase-date FX. "
            + " ".join(portfolio_accuracy["issues"][:3])
        )
    if portfolio_accuracy["excluded_pre2026_rows"]:
        st.caption(
            f"{portfolio_accuracy['excluded_pre2026_rows']} pre-2026 row(s) "
            "were excluded from the real-deployment accuracy calculation."
        )
    st.caption(
        "ASX:IBIT is measured as estimated BTC-equivalent exposure, not exact "
        "ETF custody. Selling accuracy will be shown when actual sale "
        "transactions are tracked; this portfolio editor currently records purchases."
    )

    # Current portfolio valuation. For ASX:IBIT this is a BTC-equivalent estimate
    # based on live BTC/AUD, not the exact traded ASX market price of the ETF.
    portfolio_live_btc_aud = fetch_live_btc_aud()
    if not np.isfinite(portfolio_live_btc_aud) or portfolio_live_btc_aud <= 0:
        try:
            _end = dt.date.today()
            _start = _end - dt.timedelta(days=10)
            _btc_hist = fetch_btc_history(_start, _end)
            _fx_hist = fetch_aud_usd_rates(_start, _end)
            if (
                _btc_hist is not None and not _btc_hist.empty and
                _fx_hist is not None and not _fx_hist.empty
            ):
                _latest_btc_usd = float(_btc_hist["price"].dropna().iloc[-1])
                _fx_series = pd.Series(_fx_hist, dtype=float).dropna()
                _latest_usd_per_aud = float(_fx_series.iloc[-1])
                if _latest_btc_usd > 0 and _latest_usd_per_aud > 0:
                    portfolio_live_btc_aud = _latest_btc_usd / _latest_usd_per_aud
        except Exception:
            portfolio_live_btc_aud = np.nan

    current_investment_value = (
        total_btc_equivalent * portfolio_live_btc_aud
        if total_btc_equivalent > 0 and np.isfinite(portfolio_live_btc_aud) and portfolio_live_btc_aud > 0
        else np.nan
    )
    unrealized_pl = (
        current_investment_value - total_cash_out
        if np.isfinite(current_investment_value) and total_cash_out > 0
        else np.nan
    )
    total_return_pct = (
        (unrealized_pl / total_cash_out) * 100.0
        if np.isfinite(unrealized_pl) and total_cash_out > 0
        else np.nan
    )

    v1, v2, v3 = st.columns(3)
    v1.metric(
        "Current Investment Value",
        "n/a" if not np.isfinite(current_investment_value) else f"A${current_investment_value:,.0f}",
        help="Estimated from total BTC-equivalent exposure × current BTC/AUD. For ASX:IBIT this is an economic BTC-equivalent estimate, not the exact live ASX ETF market value.",
    )
    v2.metric(
        "Unrealised Return",
        "n/a" if not np.isfinite(unrealized_pl) else f"A${unrealized_pl:,.0f}",
    )
    v3.metric(
        "Return",
        "n/a" if not np.isfinite(total_return_pct) else f"{total_return_pct:+.2f}%",
        help="(Current estimated investment value − total cash paid including brokerage/fees) ÷ total cash paid.",
    )
    if np.isfinite(portfolio_live_btc_aud):
        st.caption(
            f"Portfolio valuation uses BTC/AUD ≈ A${portfolio_live_btc_aud:,.0f}. "
            "ASX:IBIT value is estimated from BTC-equivalent exposure, so it can differ from the ETF's exact live ASX market value due to tracking difference, fees and market pricing."
        )

    clean = render_calculated_transactions(st, clean, portfolio_accuracy, saved_btc_usd_quote)

    export_clean = clean.drop(columns=["_purchase_date"], errors="ignore")
    st.download_button(
        "Download Portfolio CSV",
        data=export_clean.to_csv(index=False).encode("utf-8"),
        file_name="btc_portfolio_asx_ibit.csv",
        mime="text/csv",
        key="portfolio_download",
    )

    st.subheader("Decision History")
    st.caption("Optional audit trail: what the model showed versus what you actually bought.")

    decision_cols = [
        "Date", "BTC Price AUD", "Risk", "Better Entry Chance %",
        "Model Recommendation AUD", "Actual Purchase AUD", "Asset"
    ]
    saved_decisions = browser_state.get("decision_rows", []) if isinstance(browser_state, dict) else []
    decision_df = pd.DataFrame(saved_decisions) if isinstance(saved_decisions, list) and saved_decisions else pd.DataFrame(columns=decision_cols)
    for col in decision_cols:
        if col not in decision_df.columns:
            decision_df[col] = ""
    decision_df = decision_df[decision_cols]

    decision_upload = st.file_uploader(
        "Load decision-history CSV (optional)", type=["csv"], key="decision_csv_upload"
    )
    if decision_upload is not None:
        try:
            decision_df = pd.read_csv(decision_upload)
            for col in decision_cols:
                if col not in decision_df.columns:
                    decision_df[col] = ""
            decision_df = decision_df[decision_cols]
        except Exception as exc:
            st.error(f"Could not read decision-history CSV: {exc}")
            decision_df = pd.DataFrame(columns=decision_cols)

    edited_decisions = st.data_editor(
        decision_df, num_rows="dynamic", width="stretch", hide_index=True,
        key="decision_history_editor"
    )
    st.download_button(
        "Download Decision History CSV",
        data=edited_decisions.to_csv(index=False).encode("utf-8"),
        file_name="btc_dca_decision_history.csv",
        mime="text/csv",
        key="decision_download",
    )

    # Automatic browser persistence for portfolio + decision history.
    # Browser-local online version: commit portfolio only after the form submit.
    # Session state remains authoritative during the current browser session.
    browser_state["decision_rows"] = edited_decisions[decision_cols].to_dict(orient="records")

    if st.session_state.pop("portfolio_save_pending", False):
        # The buy-only legacy editor must keep recorded SALES written in
        # Cycle Trading. Fail closed if another session has saved new
        # transactions since this editor loaded its snapshot.
        fresh_saved, fresh_error = load_portfolio()
        if fresh_error:
            saved_ok, save_error = False, fresh_error
        else:
            try:
                merged = merge_legacy_purchase_editor(
                    saved_portfolio, fresh_saved,
                    edited_buys=export_clean[portfolio_cols].to_dict(orient="records"),
                    starting_capital_aud=float(starting_portfolio_capital),
                )
                browser_state["portfolio"] = merged
                saved_ok, save_error = save_portfolio(merged)
            except ValueError as exc:
                saved_ok, save_error = False, str(exc)
        if saved_ok:
            _save_shared_portfolio(browser_state["portfolio"])
            shared_portfolio = browser_state["portfolio"].copy()
            _save_browser_state(browser_state)
            st.success("Portfolio saved and verified in the persistent database.")
            # Verification is computed near the top of this script. Rerun so
            # DCA Today reloads the just-verified durable portfolio rather than
            # retaining the pre-save fail-closed state for this browser session.
            st.rerun()
        else:
            # Do not write a stale buy-only browser copy over saved
            # SALE transactions when the shared Google state has changed.
            st.error(
                f"Portfolio save not applied: {save_error}. Refresh your "
                "portfolio to reconcile purchases and sales before retrying."
            )
    else:
        _save_browser_state(browser_state)
        st.caption("Portfolio changes are committed only when you press “Save Portfolio Changes”.")

    if not LOCAL_STORAGE_AVAILABLE:
        st.caption("Browser recovery storage is unavailable; persistent database saving remains active.")
