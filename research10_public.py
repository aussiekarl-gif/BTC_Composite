"""Standalone public entry point for the Research 10.0 page only.

Deploy this file as a separate Streamlit Community Cloud app. It deliberately
does not import or render the main BTC Dynamic DCA launcher.
"""
from pathlib import Path
import runpy
import streamlit as st

ROOT = Path(__file__).resolve().parent

st.set_page_config(
    page_title="Research 10.0 — On-Chain Risk",
    page_icon="₿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# No sidebar, app navigation, or route back to the private portfolio dashboard.
st.markdown(
    """
    <style>
    [data-testid="stSidebar"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="stSidebarNav"],
    [data-testid="stHeader"] { display: none !important; }
    [data-testid="stMainBlockContainer"] { padding-top: 1rem !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# Execute the Research 10 page directly. The page loads only its on-chain
# research datasets from this repository and contains no portfolio widgets.
runpy.run_path(
    str(ROOT / "engines" / "research" / "cowen_onchain_risk_app.py"),
    run_name="__main__",
)
