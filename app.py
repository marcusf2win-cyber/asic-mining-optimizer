"""Streamlit web dashboard for the High-Density Compute Thermal & Power Optimizer."""

from __future__ import annotations

import json
import time
from dataclasses import asdict
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from streamlit_option_menu import option_menu

import engine
from ui.charts import (
    build_mining_performance_chart as build_mining_performance_chart_ui,
)
from ui.charts import (
    build_sparkline_chart as build_sparkline_chart_ui,
)
from ui.charts import (
    build_system_status_gauge as build_system_status_gauge_ui,
)
from ui.components import (
    build_activity_feed_html as build_activity_feed_html_ui,
)
from ui.components import (
    build_header_html as build_header_html_ui,
)
from ui.components import (
    build_hardware_overview_html as build_hardware_overview_html_ui,
)
from ui.components import (
    build_kpi_icon_html,
)
from ui.components import (
    build_status_rows_html,
)
from ui.theme import PREMIUM_CSS


PROFILES_PATH = Path(__file__).with_name("profiles.json")
LOGO_PATH = Path(__file__).with_name("assets") / "logo.png"
SIDEBAR_QUERY_KEYS = [
    "app_mode",
    "miner_model",
    "custom_hashrate",
    "custom_max_watts",
    "custom_purchase_price",
    "circuit_breaker",
    "off_peak_rate",
    "peak_rate",
    "solar_generation_kw",
    "hosting_rate",
    "cooling_mode",
    "days",
    "stress_test",
    "winter_heating_credit",
    "wattage_target_pct",
    "peak_throttle_pct",
]
QUERY_PARAM_TYPES = {
    "app_mode": str,
    "miner_model": str,
    "custom_hashrate": float,
    "custom_max_watts": int,
    "custom_purchase_price": int,
    "circuit_breaker": str,
    "off_peak_rate": float,
    "peak_rate": float,
    "solar_generation_kw": float,
    "hosting_rate": float,
    "cooling_mode": str,
    "days": int,
    "stress_test": bool,
    "winter_heating_credit": bool,
    "wattage_target_pct": int,
    "peak_throttle_pct": int,
}

BRAND_LOGO_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect x="8" y="8" width="48" height="48" rx="4" fill="#131720" stroke="#D97706" stroke-width="2"/>
  <path d="M20 22h24v20H20z" fill="none" stroke="#8B949E" stroke-width="1.5"/>
  <path d="M16 16v8M16 40v8M48 16v8M48 40v8M16 16h8M40 16h8M16 48h8M40 48h8" stroke="#D97706" stroke-width="2"/>
  <path d="M33 20c-6 0-10 4-10 10s4 10 10 10c4 0 7-2 9-5l-4-2c-1 2-3 3-5 3-3 0-5-2-5-6s2-6 5-6c2 0 4 1 5 3l4-2c-2-3-5-5-9-5z" fill="#D97706"/>
</svg>
""".strip()

INDUSTRIAL_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');
:root { color-scheme: dark; }
.stApp {
  background: #0B0E14;
  color: #D1D5DB;
  font-family: Inter, sans-serif;
}
footer[data-testid="stFooter"], #MainMenu {
  visibility: hidden;
}
header[data-testid="stHeader"] {
  visibility: visible;
  background: transparent;
}
header[data-testid="stHeader"] [data-testid="stToolbar"],
header[data-testid="stHeader"] [data-testid="stDecoration"],
header[data-testid="stHeader"] [data-testid="stStatusWidget"] {
  visibility: hidden;
}
header[data-testid="stHeader"] [data-testid="stExpandSidebarButton"] {
  visibility: visible;
  position: fixed;
  top: 10px;
  left: 10px;
  z-index: 1002;
  color: #D97706;
  background: #131720;
  border: 1px solid #232A36;
  border-radius: 4px;
}
button[data-testid="stSidebarCollapseButton"] {
  visibility: visible;
  z-index: 1001;
  color: #D97706;
  background: #131720;
  border: 1px solid #232A36;
  border-radius: 4px;
}
[data-testid="stSidebar"] {
  background: #0B0E14;
  border-right: 1px solid #232A36;
}
[data-testid="stSidebar"] > div {
  padding-top: 1.25rem;
}
[data-testid="stLogo"] {
  width: 58px !important;
  height: 58px !important;
  max-width: 58px !important;
  max-height: 58px !important;
  margin: 8px 0 12px 4px;
  object-fit: contain;
}
[data-testid="stMetric"] {
  background: #131720;
  border: 1px solid #232A36;
  border-left: 2px solid #D97706;
  border-radius: 4px;
  height: 132px;
  min-height: 132px;
  overflow: hidden;
}
[data-testid="stDataFrame"],
[data-testid="stDataFrame"] * {
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}
[data-testid="stDataFrame"] {
  border: 1px solid #232A36;
  border-radius: 4px;
  overflow: hidden;
}
[data-testid="stDataFrame"] [role="grid"] {
  min-width: 100% !important;
}
[data-testid="stExpander"] {
  background: #131720;
  border: 1px solid #232A36;
  border-radius: 4px;
  overflow: hidden;
}
.stButton > button, .stDownloadButton > button {
  border: 1px solid #232A36;
  border-radius: 4px;
  background: #131720;
  color: #D1D5DB;
  font-weight: 500;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #D97706;
}
.stButton > button[kind="primary"] {
  background: #D97706;
  border-color: #D97706;
  color: #0B0E14;
}
button[data-baseweb="tab"] {
  border-radius: 4px 4px 0 0;
  color: #8B949E;
  font-weight: 650;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: #D97706;
  border-bottom-color: #D97706;
}
[data-testid="stButtonGroup"] button,
[data-testid="stButtonGroup"] [role="button"] {
  min-width: 86px;
  padding: 7px 12px;
  white-space: nowrap;
}
.asic-status-bar {
  display: flex;
  align-items: center;
  min-height: 44px;
  margin: 8px 0 18px;
  border: 1px solid #232A36;
  border-radius: 4px;
  background: #131720;
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}
.asic-status-bar__item {
  flex: 1;
  padding: 9px 14px;
  border-right: 1px solid #232A36;
  color: #8B949E;
  font-size: 11px;
  letter-spacing: .04em;
}
.asic-status-bar__item:last-child { border-right: 0; }
.asic-status-bar__item strong {
  display: block;
  margin-top: 2px;
  color: #D1D5DB;
  font-size: 13px;
  font-weight: 500;
  letter-spacing: normal;
}
.asic-status-bar__item--accent strong { color: #D97706; }
.stMetric [data-testid="stMetricValue"],
.stMetric [data-testid="stMetricDelta"],
[data-testid="stDataFrame"],
.hardware-card__label,
.hardware-card__badge {
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}
.hardware-card {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 24px;
  align-items: center;
  padding: 22px;
  margin: 12px 0 22px;
  border: 1px solid #232A36;
  border-radius: 4px;
  background: #131720;
}
.hardware-card__icon { width: 100%; max-height: 150px; }
.hardware-card h2 { margin: 0 0 8px; color: #D1D5DB; }
.hardware-card__badges { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:16px; }
.hardware-card__badge {
  padding: 6px 10px;
  border: 1px solid #232A36;
  border-radius: 4px;
  background: #0B0E14;
  color: #D97706;
  font-weight: 700;
}
.hardware-card__badge--orange { color:#D97706; }
.hardware-card__bar {
  height: 10px;
  overflow: hidden;
  border-radius: 4px;
  background: #232A36;
}
.hardware-card__bar span {
  display:block;
  height:100%;
  border-radius:4px;
  background: #D97706;
}
.hardware-card__label {
  display:flex;
  justify-content:space-between;
  margin-top:8px;
  color:#8B949E;
  font-size:13px;
}
</style>
"""

BITCOIN_DASHBOARD_CSS = """
<style>
:root { color-scheme: dark; }
.stApp {
  background: #07080A;
  color: #FFFFFF;
  font-family: Inter, sans-serif;
}
header[data-testid="stHeader"] {
  background: #07080A;
  border-bottom: 1px solid #1B1E25;
}
header[data-testid="stHeader"] [data-testid="stToolbar"],
header[data-testid="stHeader"] [data-testid="stDecoration"],
header[data-testid="stHeader"] [data-testid="stStatusWidget"] {
  visibility: hidden;
}
[data-testid="stSidebar"] {
  background: #07080A;
  border-right: 1px solid #1B1E25;
}
[data-testid="stSidebar"] > div {
  padding: 1.25rem 1rem 1.5rem;
}
[data-testid="stSidebar"] [data-testid="stImage"] {
  display: flex;
  justify-content: center;
  margin: 0 auto 18px;
}
[data-testid="stSidebar"] [data-testid="stImage"] img {
  width: 174px !important;
  height: 174px !important;
  object-fit: contain;
  border-radius: 12px;
  border: 1px solid rgba(247,147,26,.35);
  box-shadow: 0 0 28px rgba(247,147,26,.10);
}
[data-testid="stVerticalBlockBorderWrapper"] {
  background: #0F1116;
  border: 1px solid rgba(247,147,26,.35) !important;
  border-radius: 12px !important;
  box-shadow: 0 8px 28px rgba(247,147,26,.08);
  overflow: hidden;
}
[data-testid="stMetric"] {
  background: transparent;
  border: 0;
  border-radius: 0;
  min-height: 112px;
  padding: 10px 12px;
}
[data-testid="stMetricLabel"] {
  color: #8B949E;
  font-size: 12px;
  letter-spacing: .03em;
  text-transform: uppercase;
}
[data-testid="stMetricValue"] {
  color: #FFFFFF;
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
  font-weight: 700;
}
[data-testid="stMetricDelta"] {
  font-family: "JetBrains Mono", monospace;
  font-variant-numeric: tabular-nums;
}
[data-testid="stDataFrame"] {
  border: 1px solid #232A36;
  border-radius: 12px;
  overflow: hidden;
}
.stButton > button, .stDownloadButton > button {
  border: 1px solid rgba(247,147,26,.38);
  border-radius: 8px;
  background: #0F1116;
  color: #FFFFFF;
  font-weight: 600;
}
.stButton > button[kind="primary"] {
  background: #F7931A;
  border-color: #F7931A;
  color: #07080A;
  box-shadow: 0 0 22px rgba(247,147,26,.18);
}
button[data-baseweb="tab"] {
  border-radius: 8px 8px 0 0;
  color: #8B949E;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: #F7931A;
  border-bottom-color: #F7931A;
}
.bitcoin-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 18px;
  margin: 8px 0 20px;
  padding: 18px 20px;
  border: 1px solid rgba(247,147,26,.35);
  border-radius: 12px;
  background: #0F1116;
  box-shadow: 0 8px 28px rgba(247,147,26,.08);
}
.bitcoin-header h1 {
  margin: 0;
  color: #FFFFFF;
  font-size: clamp(26px, 3vw, 38px);
  line-height: 1.1;
}
.bitcoin-header p {
  margin: 5px 0 0;
  color: #8B949E;
}
.live-status {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #8B949E;
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  white-space: nowrap;
}
.live-status__dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #22C55E;
  box-shadow: 0 0 12px rgba(34,197,94,.55);
}
.card-title {
  margin: 0 0 12px;
  color: #FFFFFF;
  font-size: 15px;
  font-weight: 600;
}
.card-subtitle {
  color: #8B949E;
  font-size: 12px;
}
.kpi-icon {
  display: inline-grid;
  place-items: center;
  width: 34px;
  height: 34px;
  margin-bottom: 8px;
  border: 1px solid rgba(247,147,26,.45);
  border-radius: 50%;
  background: rgba(247,147,26,.12);
  color: #F7931A;
  font-family: "JetBrains Mono", monospace;
  font-size: 14px;
  font-weight: 700;
}
.hardware-overview {
  display: grid;
  grid-template-columns: 150px 1fr;
  gap: 20px;
  align-items: center;
  padding: 18px;
}
.hardware-overview__icon { width: 100%; }
.hardware-overview__name {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-bottom: 14px;
  color: #FFFFFF;
  font-size: 18px;
  font-weight: 600;
}
.online-pill {
  padding: 3px 8px;
  border-radius: 999px;
  background: rgba(34,197,94,.12);
  color: #22C55E;
  font-size: 11px;
  font-weight: 600;
}
.hardware-spec {
  display: flex;
  justify-content: space-between;
  padding: 7px 0;
  border-bottom: 1px solid #232A36;
  color: #8B949E;
  font-family: "JetBrains Mono", monospace;
  font-size: 12px;
  font-variant-numeric: tabular-nums;
}
.hardware-spec:last-child { border-bottom: 0; }
.hardware-spec strong { color: #FFFFFF; font-weight: 500; }
.activity-feed {
  padding: 10px 18px 16px;
}
.activity-row {
  display: grid;
  grid-template-columns: 28px 1fr auto;
  gap: 10px;
  align-items: center;
  padding: 10px 0;
  border-bottom: 1px solid #232A36;
}
.activity-row:last-child { border-bottom: 0; }
.activity-icon {
  display: grid;
  place-items: center;
  width: 26px;
  height: 26px;
  border-radius: 50%;
  background: rgba(247,147,26,.14);
  color: #F7931A;
  font-weight: 700;
}
.activity-copy { color: #FFFFFF; font-size: 12px; }
.activity-time {
  color: #8B949E;
  font-family: "JetBrains Mono", monospace;
  font-size: 11px;
}
.system-status-row {
  display: flex;
  align-items: center;
  gap: 9px;
  padding: 7px 0;
  color: #8B949E;
  font-size: 12px;
}
.system-status-row span {
  color: #22C55E;
  font-weight: 700;
}
.sidebar-callout {
  margin-top: 22px;
  padding: 16px;
  border: 1px solid rgba(247,147,26,.35);
  border-radius: 12px;
  background: #0F1116;
  box-shadow: 0 8px 28px rgba(247,147,26,.08);
}
.sidebar-callout strong {
  display: block;
  color: #FFFFFF;
  font-size: 14px;
  margin-bottom: 6px;
}
.sidebar-callout p {
  color: #8B949E;
  font-size: 12px;
  line-height: 1.45;
}
</style>
"""


PRESETS = {
    "Fresno Summer Peak": {
        "app_mode": "Simulation",
        "miner_model": "Antminer S21 (200 TH/s, 3500W)",
        "cooling_mode": "Air Ducting",
        "off_peak_rate": 0.32,
        "peak_rate": 0.48,
        "days": 30,
        "solar_generation_kw": 0.0,
        "circuit_breaker": "240V 20A",
        "stress_test": True,
        "winter_heating_credit": False,
        "hosting_rate": 0.075,
    },
    "Winter Space-Heater Mode": {
        "app_mode": "Simulation",
        "miner_model": "Antminer S21 (200 TH/s, 3500W)",
        "cooling_mode": "Air Ducting",
        "off_peak_rate": 0.32,
        "peak_rate": 0.48,
        "days": 30,
        "solar_generation_kw": 0.0,
        "circuit_breaker": "240V 20A",
        "stress_test": False,
        "winter_heating_credit": True,
        "hosting_rate": 0.075,
    },
    "120V Quiet Home Miner": {
        "app_mode": "Simulation",
        "miner_model": "Bitaxe Supra Home Unit (0.7 TH/s, 15W)",
        "cooling_mode": "Air Ducting",
        "off_peak_rate": 0.32,
        "peak_rate": 0.48,
        "days": 30,
        "solar_generation_kw": 0.0,
        "circuit_breaker": "120V 15A",
        "stress_test": False,
        "winter_heating_credit": False,
        "hosting_rate": 0.075,
    },
}


def load_profile_defaults() -> Dict[str, Any]:
    try:
        profile = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        st.error(f"Unable to load profiles.json: {exc}")
        return {
            "utility_rates": {"off_peak": 0.32, "peak": 0.48},
            "circuit_breaker": "240V 20A",
            "favorite_miner": "Antminer S21 (200 TH/s, 3500W)",
        }
    required = {"utility_rates", "circuit_breaker", "favorite_miner"}
    if not required.issubset(profile):
        st.error("profiles.json is missing required personal defaults")
        return {
            "utility_rates": {"off_peak": 0.32, "peak": 0.48},
            "circuit_breaker": "240V 20A",
            "favorite_miner": "Antminer S21 (200 TH/s, 3500W)",
        }
    return profile


def parse_query_param(key: str, raw_value: Any) -> Any:
    value = raw_value[0] if isinstance(raw_value, list) else raw_value
    value = str(value)
    value_type = QUERY_PARAM_TYPES[key]
    if value_type is bool:
        normalized = value.lower()
        if normalized not in {"true", "false"}:
            raise ValueError(f"{key} must be true or false")
        return normalized == "true"
    return value_type(value)


def initialize_query_params() -> None:
    if st.session_state.get("query_params_initialized", False):
        return
    for key in SIDEBAR_QUERY_KEYS:
        if key not in st.query_params:
            continue
        try:
            st.session_state[key] = parse_query_param(
                key,
                st.query_params[key],
            )
        except (ValueError, TypeError) as exc:
            st.error(f"Invalid URL setting for {key}: {exc}")
    st.session_state["query_params_initialized"] = True


def sync_query_params() -> None:
    for key in SIDEBAR_QUERY_KEYS:
        value = st.session_state.get(key)
        if value is None:
            continue
        st.query_params[key] = (
            "true" if value is True else "false" if value is False else str(value)
        )


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_weather_forecast() -> Dict[str, Any]:
    return engine.fetch_open_meteo_forecast()


def apply_preset(preset_name: str) -> None:
    for key, value in PRESETS[preset_name].items():
        st.session_state[key] = value
    st.rerun()


def set_session_default(key: str, value: Any) -> None:
    st.session_state.setdefault(key, value)


def apply_dark_theme(figure: go.Figure) -> go.Figure:
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=300,
        font={"color": "#D1D5DB", "family": "Inter, sans-serif"},
        margin={"l": 52, "r": 24, "t": 52, "b": 44},
        title={
            "font": {
                "family": "Inter, sans-serif",
                "size": 15,
                "color": "#D1D5DB",
            },
            "x": 0.02,
            "xanchor": "left",
        },
        hoverlabel={
            "bgcolor": "#131720",
            "bordercolor": "#232A36",
            "font": {"family": "JetBrains Mono, monospace", "color": "#D1D5DB"},
        },
        legend={
            "orientation": "h",
            "x": 0,
            "y": 1.08,
            "xanchor": "left",
            "yanchor": "bottom",
            "font": {"family": "JetBrains Mono, monospace", "size": 11},
        },
        xaxis={
            "gridcolor": "rgba(0,0,0,0)",
            "zeroline": False,
            "linecolor": "#232A36",
            "tickfont": {"family": "JetBrains Mono, monospace"},
        },
        yaxis={
            "gridcolor": "rgba(255,255,255,0.05)",
            "zeroline": False,
            "linecolor": "#232A36",
            "tickfont": {"family": "JetBrains Mono, monospace"},
        },
        yaxis2={
            "gridcolor": "rgba(255,255,255,0.05)",
            "zeroline": False,
            "linecolor": "#232A36",
            "tickfont": {"family": "JetBrains Mono, monospace"},
        },
        bargap=0.36,
    )
    return figure


def svg_data_uri(svg: str) -> str:
    return f"data:image/svg+xml,{quote(svg, safe='')}"


def build_status_bar_html(
    bitcoin_price_usd: float,
    circuit_utilization_pct: float,
    active_profile: str,
) -> str:
    return f"""
<div class="asic-status-bar">
  <div class="asic-status-bar__item asic-status-bar__item--accent">
    SYSTEM STATUS <strong>READY</strong>
  </div>
  <div class="asic-status-bar__item">
    LIVE BTC <strong>${bitcoin_price_usd:,.0f}</strong>
  </div>
  <div class="asic-status-bar__item">
    CIRCUIT UTILIZATION <strong>{circuit_utilization_pct:.1f}%</strong>
  </div>
  <div class="asic-status-bar__item">
    ACTIVE PROFILE <strong>{escape(active_profile)}</strong>
  </div>
</div>
"""


def build_hardware_spec_card_html(
    miner_model: str,
    profile: Dict[str, Any],
    wattage_target_pct: int,
) -> str:
    hardware_title = {
        "Antminer S21 (200 TH/s, 3500W)": "ANTMINER S21",
        "Antminer S19k Pro (120 TH/s, 2760W)": "ANTMINER S19K PRO",
        "Bitaxe Supra Home Unit (0.7 TH/s, 15W)": "BITAXE SUPRA",
    }.get(miner_model, "CUSTOM ASIC")
    power_draw_w = round(profile["max_watts"] * wattage_target_pct / 100)
    power_pct = min(100, max(0, wattage_target_pct))
    hardware_svg = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 240 150">
  <rect x="18" y="18" width="204" height="114" rx="4" fill="#131720" stroke="#232A36" stroke-width="1.5"/>
  <rect x="40" y="38" width="160" height="72" rx="4" fill="#0B0E14" stroke="#8B949E" stroke-width="1.5"/>
  <g fill="#D97706">
    <rect x="54" y="52" width="28" height="18" rx="3"/>
    <rect x="90" y="52" width="28" height="18" rx="3"/>
    <rect x="126" y="52" width="28" height="18" rx="3"/>
    <rect x="162" y="52" width="24" height="18" rx="3"/>
    <rect x="54" y="78" width="28" height="18" rx="3"/>
    <rect x="90" y="78" width="28" height="18" rx="3"/>
    <rect x="126" y="78" width="28" height="18" rx="3"/>
    <rect x="162" y="78" width="24" height="18" rx="3"/>
  </g>
  <g stroke="#D97706" stroke-width="2" stroke-linecap="square">
    <path d="M28 30h12M28 120h12M200 30h12M200 120h12"/>
  </g>
  <circle cx="120" cy="64" r="8" fill="#8B949E"/>
</svg>
"""
    return f"""
<div class="hardware-card">
  <div class="hardware-card__icon">{hardware_svg}</div>
  <div>
    <h2>{escape(hardware_title)}</h2>
    <div class="hardware-card__badges">
      <span class="hardware-card__badge">{profile['hashrate_ths']:g} TH/s RATED</span>
      <span class="hardware-card__badge hardware-card__badge--orange">{profile['base_efficiency_j_th']:g} J/TH</span>
    </div>
    <div class="hardware-card__label">
      <span>POWER DRAW</span>
      <span>{power_draw_w:,}W / {profile['max_watts']:,}W</span>
    </div>
    <div class="hardware-card__bar"><span style="width:{power_pct}%"></span></div>
  </div>
</div>
"""


def build_cooling_schematic_svg(
    peak_chip_temp_c: float,
    cooling_mode: str,
) -> str:
    arrow_color = "#D97706"
    exhaust_label = (
        "LIQUID RADIATOR"
        if cooling_mode == "Liquid Immersion"
        else "HOT EXHAUST"
    )
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 260">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
      <path d="M0 0L10 5L0 10z" fill="{arrow_color}"/>
    </marker>
  </defs>
  <rect x="10" y="10" width="880" height="240" rx="4" fill="#131720" stroke="#232A36" stroke-width="1"/>
  <g fill="#0B0E14" stroke="#232A36" stroke-width="1.5">
    <rect x="55" y="74" width="175" height="112" rx="4"/>
    <rect x="360" y="74" width="180" height="112" rx="4"/>
    <rect x="670" y="74" width="175" height="112" rx="4"/>
  </g>
  <path d="M230 130H350" stroke="#8B949E" stroke-width="1.5" marker-end="url(#arrow)"/>
  <path d="M540 130H660" stroke="{arrow_color}" stroke-width="1.5" marker-end="url(#arrow)"/>
  <g fill="#D1D5DB" font-family="JetBrains Mono,monospace" text-anchor="middle">
    <text x="142" y="122" font-size="14">COLD INTAKE</text>
    <text x="142" y="148" font-size="11" fill="#8B949E">AMBIENT AIRFLOW</text>
    <text x="450" y="122" font-size="14">ASIC CORE</text>
    <text x="450" y="148" font-size="11" fill="#8B949E">THERMAL LOAD</text>
    <text x="757" y="122" font-size="14">{exhaust_label}</text>
    <text x="757" y="148" font-size="11" fill="#8B949E">COOLING DISCHARGE</text>
  </g>
  <g transform="translate(365 212)">
    <rect width="170" height="34" rx="4" fill="#0B0E14" stroke="#232A36" stroke-width="1"/>
    <text x="85" y="22" fill="#D97706" font-family="JetBrains Mono,monospace" font-size="12" text-anchor="middle">
      PEAK {peak_chip_temp_c:.1f}°C
    </text>
  </g>
</svg>
"""


def build_cumulative_profit_chart(
    auto: engine.SimulationSummary,
    stock: engine.SimulationSummary,
) -> go.Figure:
    figure = go.Figure()
    for label, summary in (("Optimized", auto), ("Baseline", stock)):
        daily_profit = [
            sum(
                item.effective_net_profit_usd
                for item in summary.history[
                    day * engine.INTERVALS_PER_DAY :
                    (day + 1) * engine.INTERVALS_PER_DAY
                ]
            )
            for day in range(summary.total_days)
        ]
        cumulative = [
            sum(daily_profit[: index + 1]) for index in range(summary.total_days)
        ]
        figure.add_trace(
            go.Scatter(
                x=list(range(1, summary.total_days + 1)),
                y=cumulative,
                mode="lines",
                name=label,
                line={
                    "color": "#F59E0B" if label == "Optimized" else "#4B5563",
                    "dash": "solid" if label == "Optimized" else "dash",
                    "width": 2,
                },
            )
        )
    figure.update_layout(
        title="Cumulative Net Profit",
        xaxis_title="Simulation Day",
        yaxis_title="Net Profit (USD)",
        hovermode="x unified",
        showlegend=True,
    )
    return apply_dark_theme(figure)


def build_daily_profile_chart(summary: engine.SimulationSummary) -> go.Figure:
    day_index = min(14, summary.total_days - 1)
    day_history = summary.history[
        day_index * engine.INTERVALS_PER_DAY :
        (day_index + 1) * engine.INTERVALS_PER_DAY
    ]
    hours = [
        item.telemetry.interval_idx % engine.INTERVALS_PER_DAY
        * engine.INTERVAL_MINUTES
        / 60.0
        for item in day_history
    ]
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=hours,
            y=[item.telemetry.total_power_w for item in day_history],
            mode="lines",
            name="Wattage",
            line={"color": "#F59E0B", "width": 2},
        )
    )
    figure.add_trace(
        go.Scatter(
            x=hours,
            y=[item.telemetry.ambient_temp_c for item in day_history],
            mode="lines",
            name="Ambient Temperature",
            line={"color": "#4B5563", "dash": "dash", "width": 1.5},
            yaxis="y2",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=hours,
            y=[item.telemetry.chip_temp_c for item in day_history],
            mode="lines",
            name="Chip Temperature",
            line={"color": "#F59E0B", "width": 1.5},
            yaxis="y2",
        )
    )
    figure.update_layout(
        title=f"24-Hour Wattage and Temperature Profile (Day {day_index + 1})",
        xaxis_title="Hour of Day",
        yaxis={"title": "Wattage (W)"},
        yaxis2={
            "title": "Temperature (°C)",
            "overlaying": "y",
            "side": "right",
            "range": [15, 95],
        },
        legend={"orientation": "h"},
        hovermode="x unified",
        showlegend=True,
    )
    return apply_dark_theme(figure)


def build_cooling_roi_chart(
    air: engine.SimulationSummary,
    liquid: engine.SimulationSummary,
) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Bar(
            x=["Air Ducting", "Liquid Immersion"],
            y=[air.total_net_profit_usd, liquid.total_net_profit_usd],
            name="Total Net Profit",
            marker_color=["#4B5563", "#F59E0B"],
        )
    )
    figure.update_layout(
        title="Air Cooling vs. Liquid Immersion Net Profit",
        xaxis_title="Cooling Mode",
        yaxis_title="Net Profit (USD)",
        bargap=0.35,
    )
    return apply_dark_theme(figure)


def build_hosting_comparison_chart(
    comparison: engine.HostingComparison,
) -> go.Figure:
    figure = go.Figure(
        data=[
            go.Bar(
                x=["Home TOU", "Hosted Facility"],
                y=[
                    comparison.home_annual_net_usd,
                    comparison.hosted_annual_net_usd,
                ],
                marker_color=["#4B5563", "#F59E0B"],
            )
        ]
    )
    figure.update_layout(
        title="12-Month Net Profit Comparison",
        xaxis_title="Setup",
        yaxis_title="Net Profit (USD)",
        bargap=0.35,
    )
    return apply_dark_theme(figure)


def build_temperature_gauge(peak_temp_c: float) -> go.Figure:
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=peak_temp_c,
            number={"suffix": "°C", "font": {"color": "#D1D5DB"}},
            title={"text": "Peak Chip Temp", "font": {"color": "#D1D5DB"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#8B949E"},
                "bar": {"color": "#D97706"},
                "steps": [
                    {"range": [0, 70], "color": "#232A36"},
                    {"range": [70, 85], "color": "#4B5563"},
                    {"range": [85, 100], "color": "#D97706"},
                ],
                "threshold": {
                    "line": {"color": "#D97706", "width": 2},
                    "thickness": 0.75,
                    "value": 85,
                },
            },
        )
    )
    return apply_dark_theme(figure)


def build_breaker_gauge(breaker_load_pct: float) -> go.Figure:
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=breaker_load_pct,
            number={"suffix": "%", "font": {"color": "#D1D5DB"}},
            title={"text": "Breaker Load", "font": {"color": "#D1D5DB"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#8B949E"},
                "bar": {"color": "#D97706"},
                "steps": [
                    {"range": [0, 80], "color": "#232A36"},
                    {"range": [80, 100], "color": "#D97706"},
                ],
                "threshold": {
                    "line": {"color": "#D97706", "width": 2},
                    "thickness": 0.75,
                    "value": 80,
                },
            },
        )
    )
    return apply_dark_theme(figure)


def build_tuning_log(summary: engine.SimulationSummary) -> pd.DataFrame:
    batch_rows = [
        item
        for item in summary.history
        if item.telemetry.interval_idx % 5 == 0
    ]
    return pd.DataFrame(
        [
            {
                "Batch": item.telemetry.interval_idx // 5 + 1,
                "Interval": item.telemetry.interval_idx,
                "Action": item.tuning_action,
                "Power Target (W)": item.power_target_w,
                "Hashrate (TH/s)": item.telemetry.hashrate_ths,
                "Efficiency (J/TH)": item.telemetry.efficiency_j_th,
                "Net Profit ($)": item.net_profit_usd,
                "Cumulative Profit ($)": item.cumulative_profit_usd,
                "Chip Temp (°C)": item.telemetry.chip_temp_c,
            }
            for item in batch_rows
        ]
    )


def build_sparkline_chart(values: List[float]) -> go.Figure:
    figure = go.Figure(
        go.Scatter(
            x=list(range(len(values))),
            y=values,
            mode="lines",
            line={"color": "#F7931A", "width": 2},
            fill="tozeroy",
            fillcolor="rgba(247,147,26,.16)",
            hoverinfo="skip",
        )
    )
    figure.update_layout(
        height=72,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        xaxis={"visible": False},
        yaxis={"visible": False},
        showlegend=False,
    )
    return figure


def build_mining_performance_chart(
    summary: engine.SimulationSummary,
    range_label: str,
) -> go.Figure:
    range_intervals = {
        "1 hour": "1h",
        "24 hours": "24h",
        "7 days": "7d",
        "30 days": "30d",
        "All": "All",
    }
    range_label = range_intervals.get(range_label, range_label)
    intervals_by_range = {
        "1h": 12,
        "24h": engine.INTERVALS_PER_DAY,
        "7d": 7 * engine.INTERVALS_PER_DAY,
        "30d": 30 * engine.INTERVALS_PER_DAY,
        "All": len(summary.history),
    }
    interval_count = intervals_by_range.get(range_label, len(summary.history))
    history = summary.history[-interval_count:]
    timestamps = [item.telemetry.timestamp for item in history]
    hash_rates = [item.telemetry.hashrate_ths for item in history]
    peak_index = max(range(len(hash_rates)), key=hash_rates.__getitem__)
    figure = go.Figure(
        go.Scatter(
            x=timestamps,
            y=hash_rates,
            mode="lines",
            line={"color": "#F7931A", "width": 2.5},
            fill="tozeroy",
            fillcolor="rgba(247,147,26,.18)",
            hovertemplate="%{x|%H:%M}<br>%{y:.2f} TH/s<extra></extra>",
        )
    )
    figure.update_layout(
        height=330,
        margin={"l": 48, "r": 18, "t": 38, "b": 42},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "JetBrains Mono, monospace", "color": "#8B949E"},
        xaxis={
            "gridcolor": "rgba(255,255,255,.04)",
            "zeroline": False,
            "linecolor": "#232A36",
            "tickformat": "%H:%M",
        },
        yaxis={
            "title": "TH/s",
            "gridcolor": "rgba(255,255,255,.05)",
            "zeroline": False,
            "linecolor": "#232A36",
            "rangemode": "tozero",
        },
        annotations=[
            go.layout.Annotation(
                x=timestamps[peak_index],
                y=hash_rates[peak_index],
                text=f"{hash_rates[peak_index]:.1f} TH/s",
                showarrow=True,
                arrowcolor="#F7931A",
                bgcolor="#F7931A",
                bordercolor="#F7931A",
                font={"color": "#07080A", "size": 11},
                xanchor="left",
                yanchor="bottom",
            )
        ],
        showlegend=False,
    )
    return figure


def build_system_status_gauge(efficiency_pct: float) -> go.Figure:
    efficiency_pct = min(100.0, max(0.0, efficiency_pct))
    figure = go.Figure(
        go.Pie(
            values=[efficiency_pct, 100.0 - efficiency_pct],
            hole=0.78,
            sort=False,
            direction="clockwise",
            textinfo="none",
            hoverinfo="skip",
            marker={
                "colors": ["#F7931A", "#232A36"],
                "line": {"color": "#0F1116", "width": 0},
            },
            rotation=90,
        )
    )
    figure.update_layout(
        height=230,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        showlegend=False,
        annotations=[
            go.layout.Annotation(
                text=f"<b>{efficiency_pct:.1f}%</b><br><span style='font-size:11px'>Optimal</span>",
                x=0.5,
                y=0.5,
                showarrow=False,
                font={"family": "JetBrains Mono, monospace", "color": "#FFFFFF", "size": 22},
            )
        ],
    )
    return figure


def build_hardware_overview_html(
    miner_model: str,
    profile: Dict[str, Any],
) -> str:
    title = {
        "Antminer S21 (200 TH/s, 3500W)": "Antminer S21",
        "Antminer S19k Pro (120 TH/s, 2760W)": "Antminer S19k Pro",
        "Bitaxe Supra Home Unit (0.7 TH/s, 15W)": "Bitaxe Supra",
    }.get(miner_model, "Custom ASIC")
    hardware_svg = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 120">
  <rect x="12" y="18" width="156" height="84" rx="8" fill="#0F1116" stroke="#F7931A" stroke-width="1.5"/>
  <rect x="28" y="32" width="124" height="56" rx="4" fill="#07080A" stroke="#232A36"/>
  <g fill="#F7931A">
    <rect x="38" y="42" width="20" height="14" rx="2"/>
    <rect x="66" y="42" width="20" height="14" rx="2"/>
    <rect x="94" y="42" width="20" height="14" rx="2"/>
    <rect x="122" y="42" width="20" height="14" rx="2"/>
    <rect x="38" y="64" width="20" height="14" rx="2"/>
    <rect x="66" y="64" width="20" height="14" rx="2"/>
    <rect x="94" y="64" width="20" height="14" rx="2"/>
    <rect x="122" y="64" width="20" height="14" rx="2"/>
  </g>
  <path d="M20 28h12M20 92h12M148 28h12M148 92h12" stroke="#F7931A" stroke-width="2"/>
</svg>
"""
    return f"""
<div class="hardware-overview">
  <div class="hardware-overview__icon">{hardware_svg}</div>
  <div>
    <div class="hardware-overview__name">{escape(title)} <span class="online-pill">Online</span></div>
    <div class="hardware-spec"><span>Hashrate</span><strong>{profile['hashrate_ths']:g} TH/s</strong></div>
    <div class="hardware-spec"><span>Power Draw</span><strong>{profile['max_watts']:,.0f} W</strong></div>
    <div class="hardware-spec"><span>Efficiency</span><strong>{profile['base_efficiency_j_th']:g} J/TH</strong></div>
  </div>
</div>
"""


def build_activity_feed_html(summary: Optional[engine.SimulationSummary]) -> str:
    if summary is None:
        events = [
            ("System ready", "Waiting for simulation"),
            ("Hardware online", "Preset loaded"),
            ("Cooling check", "Normal"),
        ]
    else:
        recent = summary.history[-4:]
        events = [
            (
                {
                    "solar": "Solar ramp applied",
                    "thermal_kill": "Thermal kill engaged",
                    "reboot": "Hashrate reboot triggered",
                    "hold": "Efficiency target stable",
                }.get(item.tuning_action, "Tuning action updated"),
                f"{item.power_target_w:,} W",
            )
            for item in recent
        ]
    rows = "".join(
        f"""
<div class="activity-row">
  <span class="activity-icon">›</span>
  <span class="activity-copy">{escape(label)}<br><span class="card-subtitle">{escape(detail)}</span></span>
  <span class="activity-time">LIVE</span>
</div>
"""
        for label, detail in events
    )
    return f'<div class="activity-feed">{rows}</div>'


def render_dashboard(
    results: Optional[Dict[str, engine.SimulationSummary]],
    market_data: Dict[str, Any],
    hardware_profile: Dict[str, Any],
    miner_model: str,
    hardware_status: str,
    status_breaker_load: float,
    app_mode: str,
) -> None:
    auto = results["auto"] if results else None
    stock = results["stock"] if results else None
    profit = auto.effective_net_profit_usd if auto else 0.0
    hash_rate = auto.avg_hashrate_ths if auto else hardware_profile["hashrate_ths"]
    revenue = auto.total_revenue_usd if auto else 0.0
    profit_delta = (
        auto.effective_net_profit_usd - stock.effective_net_profit_usd
        if auto and stock
        else 0.0
    )
    hash_delta = (
        auto.avg_hashrate_ths - stock.avg_hashrate_ths
        if auto and stock
        else 0.0
    )
    revenue_delta = (
        auto.total_revenue_usd - stock.total_revenue_usd
        if auto and stock
        else 0.0
    )
    profit_delta_pct = (
        profit_delta / abs(stock.effective_net_profit_usd) * 100
        if auto and stock and stock.effective_net_profit_usd != 0
        else 0.0
    )
    hash_delta_pct = (
        hash_delta / stock.avg_hashrate_ths * 100
        if auto and stock and stock.avg_hashrate_ths != 0
        else 0.0
    )
    revenue_delta_pct = (
        revenue_delta / stock.total_revenue_usd * 100
        if auto and stock and stock.total_revenue_usd != 0
        else 0.0
    )

    header_col, notification_col, account_col = st.columns([8, 1, 1])
    with header_col:
        st.html(
            build_header_html_ui(
                miner_model,
                market_data["bitcoin_price_usd"],
                market_data["source"],
            ),
            width="stretch",
        )
    with notification_col:
        with st.popover(
            "Notifications",
            icon=":material/notifications:",
            width="stretch",
        ):
            st.caption(
                f"Market source: {market_data['source'].title()} "
                f"· Difficulty: {market_data.get('difficulty', 0):,.0f}"
            )
    with account_col:
        with st.popover(
            "Account",
            icon=":material/account_circle:",
            width="stretch",
        ):
            st.caption(f"Mode: {app_mode}")
            st.caption(f"Miner: {miner_model}")

    dashboard_started_at = st.session_state.setdefault(
        "dashboard_started_at",
        time.time(),
    )
    uptime_seconds = max(0, int(time.time() - dashboard_started_at))
    uptime_hours, remainder = divmod(uptime_seconds, 3600)
    uptime_minutes, uptime_secs = divmod(remainder, 60)
    uptime_value = f"{uptime_hours:02d}:{uptime_minutes:02d}:{uptime_secs:02d}"
    kpi_specs = [
        ("profit", "Estimated Profit", f"${profit:,.2f}", f"{profit_delta_pct:+.2f}%", "normal"),
        ("hashrate", "Current Hashrate", f"{hash_rate:,.2f} TH/s", f"{hash_delta_pct:+.2f}%", "normal"),
        ("earned", "Total Earned", f"${revenue:,.2f}", f"{revenue_delta_pct:+.2f}%", "normal"),
        ("uptime", "Session Uptime", uptime_value, "live", "normal"),
    ]
    if auto:
        cumulative_profit = []
        cumulative_revenue = []
        running_profit = 0.0
        running_revenue = 0.0
        hash_values = []
        efficiency_values = []
        for item in auto.history:
            running_profit += item.effective_net_profit_usd
            running_revenue += item.revenue_usd
            cumulative_profit.append(running_profit)
            cumulative_revenue.append(running_revenue)
            hash_values.append(item.telemetry.hashrate_ths)
            efficiency_values.append(item.telemetry.efficiency_j_th)
    else:
        cumulative_profit = [0.0]
        cumulative_revenue = [0.0]
        hash_values = [hardware_profile["hashrate_ths"]]
        efficiency_values = [hardware_profile["base_efficiency_j_th"]]
    spark_values = [
        cumulative_profit,
        hash_values,
        cumulative_revenue,
        efficiency_values,
    ]
    kpi_columns = st.columns(4)
    for kpi_index, (column, spec, spark) in enumerate(
        zip(kpi_columns, kpi_specs, spark_values)
    ):
        icon, label, value, delta, delta_color = spec
        with column.container(border=True):
            metric_col, chart_col = st.columns([3, 2])
            metric_col.html(build_kpi_icon_html(icon), width="content")
            metric_col.metric(
                label,
                value,
                delta=delta,
                delta_color=delta_color,
            )
            chart_col.plotly_chart(
                build_sparkline_chart_ui(spark),
                width="stretch",
                config={"displayModeBar": False},
                key=f"kpi_sparkline_{kpi_index}",
            )

    performance_col, status_col = st.columns([7, 3])
    with performance_col.container(border=True):
        st.markdown("**Mining Performance**")
        range_label = st.pills(
            "Time range",
            ["1 hour", "24 hours", "7 days", "30 days", "All"],
            default="24 hours",
            key="performance_range",
            label_visibility="collapsed",
        )
        if auto:
            st.plotly_chart(
                build_mining_performance_chart_ui(auto, range_label),
                width="stretch",
                config={"displayModeBar": False},
                key="mining_performance_chart",
            )
        else:
            st.info("Run a simulation to populate mining performance.")

    with status_col.container(border=True):
        st.markdown("**System Status**")
        if auto:
            rated_efficiency = hardware_profile["base_efficiency_j_th"]
            efficiency_score = max(
                0.0,
                100.0
                - abs(
                    auto.avg_efficiency_j_th - rated_efficiency
                )
                / rated_efficiency
                * 100.0,
            )
            thermal_score = max(
                0.0,
                100.0
                - max(0.0, auto.peak_chip_temp_c - 65.0)
                / 20.0
                * 100.0,
            )
            circuit_score = max(0.0, 100.0 - status_breaker_load)
            efficiency_pct = (
                efficiency_score + thermal_score + circuit_score
            ) / 3.0
        else:
            efficiency_pct = 0.0
        st.plotly_chart(
            build_system_status_gauge_ui(efficiency_pct),
            width="stretch",
            config={"displayModeBar": False},
            key="system_status_gauge",
        )
        st.html(
            build_status_rows_html(
                hardware_status,
                auto is not None,
                auto is None or auto.peak_chip_temp_c <= 85.0,
                status_breaker_load <= 80.0,
            ),
            width="stretch",
        )

    hardware_col, activity_col = st.columns(2)
    with hardware_col.container(border=True):
        st.markdown("**Hardware Overview**")
        st.html(
            build_hardware_overview_html_ui(
                miner_model,
                hardware_profile,
                hardware_status,
            ),
            width="stretch",
        )
        if st.button(
            "View details",
            key="hardware_view_details",
            width="stretch",
        ):
            st.json(hardware_profile)
    with activity_col.container(border=True):
        st.markdown("**Recent Activity**")
        st.html(build_activity_feed_html_ui(auto), width="stretch")


def build_summary_csv(
    auto: engine.SimulationSummary,
    stock: engine.SimulationSummary,
) -> str:
    rows: List[Dict[str, object]] = []
    for label, summary in (("Stock", stock), ("Auto-Tuned", auto)):
        rows.append(
            {
                "Scenario": label,
                "Miner Model": summary.miner_model,
                "Cooling Mode": summary.cooling_type,
                "Days": summary.total_days,
                "Total Net Profit (USD)": summary.total_net_profit_usd,
                "Effective Net Profit (USD)": summary.effective_net_profit_usd,
                "Winter Heat Credit (USD)": summary.winter_heat_credit_usd,
                "Total Revenue (USD)": summary.total_revenue_usd,
                "Total Electricity Cost (USD)": summary.total_electricity_cost_usd,
                "Average Hashrate (TH/s)": summary.avg_hashrate_ths,
                "Average Efficiency (J/TH)": summary.avg_efficiency_j_th,
                "Peak Chip Temp (C)": summary.peak_chip_temp_c,
                "Power Saved (kWh)": summary.total_power_saved_kwh,
                "Break-Even Days": summary.break_even_days,
            }
        )
    return pd.DataFrame(rows).to_csv(index=False)


def poll_live_hardware(
    miner_model: str,
    custom_profile: Optional[Dict[str, Any]] = None,
) -> engine.MinerTelemetry:
    """Poll configured live hardware through the engine abstraction."""
    return engine.get_miner_telemetry(
        power_target_w=0,
        ambient_temp_c=0.0,
        cooling_type="Air Ducting",
        interval_idx=0,
        miner_model=miner_model,
        hardware_profile=custom_profile,
        live_hardware=True,
    )


def run_scenarios(
    miner_model: str,
    cooling_mode: str,
    off_peak_rate: float,
    peak_rate: float,
    days: int,
    stress_test: bool,
    solar_generation_kw: float = 0.0,
    custom_profile: Optional[Dict[str, Any]] = None,
    winter_heating_credit: bool = False,
    initial_power_w: Optional[int] = None,
    peak_power_limit_w: Optional[int] = None,
    ambient_temperatures_c: Optional[List[float]] = None,
) -> Dict[str, engine.SimulationSummary]:
    market = engine.get_live_market_data()

    stock = engine.run_simulation(
        days=days,
        cooling_type=cooling_mode,
        miner_model=miner_model,
        market_data=market,
        stress_test=stress_test,
        is_stock_baseline=True,
        off_peak_rate=off_peak_rate,
        peak_rate=peak_rate,
        solar_generation_kw=solar_generation_kw,
        hardware_profile=custom_profile,
        winter_heating_credit=winter_heating_credit,
        peak_power_limit_w=peak_power_limit_w,
        ambient_temperatures_c=ambient_temperatures_c,
    )
    auto = engine.run_simulation(
        days=days,
        cooling_type=cooling_mode,
        miner_model=miner_model,
        market_data=market,
        stress_test=stress_test,
        off_peak_rate=off_peak_rate,
        peak_rate=peak_rate,
        solar_generation_kw=solar_generation_kw,
        hardware_profile=custom_profile,
        winter_heating_credit=winter_heating_credit,
        initial_power=initial_power_w,
        peak_power_limit_w=peak_power_limit_w,
        ambient_temperatures_c=ambient_temperatures_c,
    )
    air = engine.run_simulation(
        days=days,
        cooling_type="Air Ducting",
        miner_model=miner_model,
        market_data=market,
        stress_test=stress_test,
        off_peak_rate=off_peak_rate,
        peak_rate=peak_rate,
        solar_generation_kw=solar_generation_kw,
        hardware_profile=custom_profile,
        winter_heating_credit=winter_heating_credit,
        initial_power=initial_power_w,
        peak_power_limit_w=peak_power_limit_w,
        ambient_temperatures_c=ambient_temperatures_c,
    )
    liquid = engine.run_simulation(
        days=days,
        cooling_type="Liquid Immersion",
        miner_model=miner_model,
        market_data=market,
        stress_test=stress_test,
        off_peak_rate=off_peak_rate,
        peak_rate=peak_rate,
        solar_generation_kw=solar_generation_kw,
        hardware_profile=custom_profile,
        winter_heating_credit=winter_heating_credit,
        initial_power=initial_power_w,
        peak_power_limit_w=peak_power_limit_w,
        ambient_temperatures_c=ambient_temperatures_c,
    )
    return {
        "stock": stock,
        "auto": auto,
        "air": air,
        "liquid": liquid,
        "market": market,
    }


def run_auto_optimizer(
    ambient_temperatures_c: List[float],
) -> None:
    miner_model = st.session_state["miner_model"]
    custom_profile = None
    if miner_model == engine.CUSTOM_HARDWARE_LABEL:
        custom_profile = engine.build_custom_hardware_profile(
            st.session_state["custom_hashrate"],
            st.session_state["custom_max_watts"],
            st.session_state["custom_purchase_price"],
        )
    preset = engine.get_hardware_profile(miner_model, custom_profile)
    with st.spinner("Grid-searching wattage and peak throttling rules..."):
        result = engine.optimize_configuration(
            days=st.session_state["days"],
            cooling_type=st.session_state["cooling_mode"],
            miner_model=miner_model,
            market_data=engine.get_live_market_data(),
            stress_test=st.session_state["stress_test"],
            off_peak_rate=st.session_state["off_peak_rate"],
            peak_rate=st.session_state["peak_rate"],
            solar_generation_kw=st.session_state["solar_generation_kw"],
            hardware_profile=custom_profile,
            winter_heating_credit=st.session_state[
                "winter_heating_credit"
            ],
            ambient_temperatures_c=ambient_temperatures_c,
        )
        initial_power_w = round(
            preset["max_watts"] * result.wattage_target_pct / 100
        )
        peak_power_limit_w = round(
            preset["max_watts"] * result.peak_throttle_pct / 100
        )
        scenario_results = run_scenarios(
            miner_model,
            st.session_state["cooling_mode"],
            st.session_state["off_peak_rate"],
            st.session_state["peak_rate"],
            st.session_state["days"],
            st.session_state["stress_test"],
            st.session_state["solar_generation_kw"],
            custom_profile,
            st.session_state["winter_heating_credit"],
            initial_power_w,
            peak_power_limit_w,
            ambient_temperatures_c,
        )

    st.session_state["wattage_target_pct"] = result.wattage_target_pct
    st.session_state["peak_throttle_pct"] = result.peak_throttle_pct
    st.session_state["app_mode"] = "Simulation"
    st.session_state["scenario_results"] = scenario_results
    st.session_state["market_data"] = scenario_results["market"]
    st.session_state["auto_optimizer_result"] = {
        "wattage_target_pct": result.wattage_target_pct,
        "peak_throttle_pct": result.peak_throttle_pct,
        "effective_profit_usd": (
            result.summary.effective_net_profit_usd
        ),
        "peak_chip_temp_c": result.summary.peak_chip_temp_c,
    }
    st.rerun()


st.set_page_config(
    page_title=engine.APP_TITLE,
    page_icon=None,
    layout="wide",
)
st.html(PREMIUM_CSS, width="stretch")
profile_defaults = load_profile_defaults()
set_session_default(
    "off_peak_rate",
    profile_defaults["utility_rates"]["off_peak"],
)
set_session_default(
    "peak_rate",
    profile_defaults["utility_rates"]["peak"],
)
set_session_default(
    "circuit_breaker",
    profile_defaults["circuit_breaker"],
)
set_session_default("miner_model", profile_defaults["favorite_miner"])
set_session_default("app_mode", "Simulation")
set_session_default("custom_hashrate", 100.0)
set_session_default("custom_max_watts", 3_500)
set_session_default("custom_purchase_price", 5_000)
set_session_default("solar_generation_kw", 0.0)
set_session_default("hosting_rate", engine.HOSTING_FACILITY_RATE)
set_session_default("cooling_mode", "Air Ducting")
set_session_default("days", 30)
set_session_default("stress_test", False)
set_session_default("winter_heating_credit", False)
set_session_default("wattage_target_pct", 100)
set_session_default("peak_throttle_pct", 75)
initialize_query_params()

weather_data = fetch_weather_forecast()
btc_refresh_count = st_autorefresh(
    interval=2000,
    key="btc_price_refresh",
)
if btc_refresh_count > 0:
    st.session_state["market_data"] = engine.fetch_market_data()
if "btc_history" not in st.session_state:
    st.session_state["btc_history"] = []
current_btc_price = st.session_state.get(
    "market_data",
    {
        "bitcoin_price_usd": engine.FALLBACK_BTC_PRICE_USD,
        "source": "fallback",
    },
)["bitcoin_price_usd"]
if (
    btc_refresh_count > 0
    or not st.session_state["btc_history"]
    or st.session_state["btc_history"][-1] != current_btc_price
):
    st.session_state["btc_history"].append(current_btc_price)
    st.session_state["btc_history"] = st.session_state["btc_history"][-60:]
with st.sidebar:
    st.image(str(LOGO_PATH), width=174)
    selected_page = option_menu(
        menu_title=None,
            options=["Dashboard", "Mining", "Hardware", "Settings", "Analytics", "Support"],
            icons=["grid-1x2", "cpu", "motherboard", "sliders", "graph-up", "headset"],
        default_index=0,
        orientation="vertical",
        styles={
            "container": {
                "background-color": "#0F1116",
                "border": "1px solid rgba(247,147,26,.22)",
                "border-radius": "12px",
                "padding": "6px",
            },
            "icon": {"color": "#8B949E", "font-size": "18px"},
            "nav-link": {
                "color": "#8B949E",
                "font-size": "14px",
                "padding": "10px 12px",
                "border-radius": "8px",
            },
            "nav-link-selected": {
                "background-color": "rgba(247,147,26,.16)",
                "color": "#F7931A",
                "box-shadow": "0 0 18px rgba(247,147,26,.14)",
            },
        },
        key="primary_navigation",
    )
    st.header("Control Center")
    st.caption("One-click operating profiles")
    preset_columns = st.columns(3)
    preset_names = list(PRESETS)
    for column, preset_name in zip(preset_columns, preset_names):
        if column.button(preset_name, key=f"preset_{preset_name}", width="stretch"):
            apply_preset(preset_name)

    with st.expander("Hardware & Circuit", expanded=True):
        app_mode = st.selectbox(
            "Mode: Simulation vs. Live Hardware",
            ["Simulation", "Live Hardware"],
            key="app_mode",
        )
        live_hardware_refresh_count = 0
        if app_mode == "Live Hardware":
            live_hardware_refresh_count = st_autorefresh(
                interval=10000,
                key="live_hardware_refresh",
            )
        miner_model = st.selectbox(
            "Miner Model",
            engine.HARDWARE_MODEL_OPTIONS,
            key="miner_model",
        )
        custom_profile = None
        if miner_model == engine.CUSTOM_HARDWARE_LABEL:
            set_session_default("custom_hashrate", 100.0)
            custom_hashrate = st.slider(
                "Custom Hashrate (TH/s)",
                min_value=0.1,
                max_value=500.0,
                step=0.1,
                key="custom_hashrate",
            )
            set_session_default("custom_max_watts", 3_500)
            custom_max_watts = st.slider(
                "Custom Max Watts",
                min_value=10,
                max_value=10_000,
                step=10,
                key="custom_max_watts",
            )
            set_session_default("custom_purchase_price", 5_000)
            custom_purchase_price = st.slider(
                "Custom Purchase Price ($)",
                min_value=100,
                max_value=20_000,
                step=100,
                key="custom_purchase_price",
            )
            custom_profile = engine.build_custom_hardware_profile(
                custom_hashrate,
                custom_max_watts,
                custom_purchase_price,
            )
        circuit_breaker = st.selectbox(
            "Circuit Breaker",
            list(engine.CIRCUIT_BREAKER_LIMITS),
            key="circuit_breaker",
        )

    with st.expander("Power & Solar", expanded=True):
        set_session_default("wattage_target_pct", 100)
        wattage_target_pct = st.slider(
            "Wattage Target (% of Maximum)",
            min_value=50,
            max_value=100,
            step=5,
            key="wattage_target_pct",
        )
        set_session_default("peak_throttle_pct", 75)
        peak_throttle_pct = st.selectbox(
            "Peak-Hour Throttling Rule",
            [50, 75, 100],
            format_func=lambda pct: (
                "No throttle" if pct == 100 else f"{pct}% of maximum"
            ),
            key="peak_throttle_pct",
        )
        set_session_default("off_peak_rate", engine.OFF_PEAK_RATE)
        off_peak_rate = st.slider(
            "Off-Peak Rate ($/kWh)",
            min_value=0.10,
            max_value=0.50,
            step=0.01,
            key="off_peak_rate",
        )
        set_session_default("peak_rate", engine.PEAK_RATE)
        peak_rate = st.slider(
            "Peak Rate ($/kWh)",
            min_value=0.20,
            max_value=0.70,
            step=0.01,
            key="peak_rate",
        )
        set_session_default("solar_generation_kw", 0.0)
        solar_generation_kw = st.slider(
            "Solar Generation (kW)",
            min_value=0.0,
            max_value=10.0,
            step=0.5,
            key="solar_generation_kw",
        )
        set_session_default("hosting_rate", engine.HOSTING_FACILITY_RATE)
        hosting_rate = st.slider(
            "Hosting Facility Rate ($/kWh)",
            min_value=0.03,
            max_value=0.15,
            step=0.005,
            key="hosting_rate",
        )

    with st.expander("Cooling & Scenarios", expanded=True):
        cooling_mode = st.selectbox(
            "Cooling Mode",
            list(engine.COOLING_PROFILES),
            key="cooling_mode",
        )
        set_session_default("days", 30)
        days = st.slider(
            "Simulation Days",
            min_value=7,
            max_value=90,
            key="days",
        )
        set_session_default("stress_test", False)
        stress_test = st.toggle(
            "15% Market Drop Stress Test (Day 15)",
            key="stress_test",
        )
        set_session_default("winter_heating_credit", False)
        winter_heating_credit = st.toggle(
            "Winter Heating Credit (Nov–Mar)",
            key="winter_heating_credit",
        )

    with st.expander("Personal Defaults (profiles.json)", expanded=False):
        current_profile = {
            "utility_rates": {
                "off_peak": off_peak_rate,
                "peak": peak_rate,
            },
            "circuit_breaker": circuit_breaker,
            "favorite_miner": miner_model,
        }
        profiles_json_text = st.text_area(
            "Updated profiles.json",
            value=json.dumps(current_profile, indent=2),
            height=220,
            key="profiles_json_editor",
        )
        save_profiles_clicked = st.button("Save profiles.json")
        st.download_button(
            "Download profiles.json",
            data=profiles_json_text,
            file_name="profiles.json",
            mime="application/json",
        )
        if save_profiles_clicked:
            try:
                updated_profile = json.loads(profiles_json_text)
                utility_rates = updated_profile["utility_rates"]
                if (
                    not isinstance(utility_rates["off_peak"], (int, float))
                    or not isinstance(utility_rates["peak"], (int, float))
                    or updated_profile["circuit_breaker"]
                    not in engine.CIRCUIT_BREAKER_LIMITS
                    or updated_profile["favorite_miner"]
                    not in engine.HARDWARE_MODEL_OPTIONS
                ):
                    raise ValueError("Invalid personal default values")
                PROFILES_PATH.write_text(
                    json.dumps(updated_profile, indent=2) + "\n",
                    encoding="utf-8",
                )
            except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
                st.error(f"Unable to save profiles.json: {exc}")
            else:
                st.success("profiles.json saved to the repository")
                st.rerun()

    run_clicked = False
    poll_clicked = False
    if app_mode == "Simulation":
        run_clicked = st.button("Run Simulation", type="primary")
    else:
        poll_clicked = st.button("Poll Live Hardware", type="primary")
    sync_query_params()
    st.html(
        """
<div class="sidebar-callout">
  <strong>Optimize Your Mining Performance</strong>
  <p>Enable the auto-tuner to select a safe, high-profit operating profile.</p>
</div>
""",
        width="stretch",
    )
    sidebar_auto_optimize_clicked = st.button(
        "Enable Auto-Optimize ->",
        type="primary",
        width="stretch",
        key="sidebar_auto_optimize",
    )
    if sidebar_auto_optimize_clicked:
        run_auto_optimizer(weather_data["temperatures_c"])
    sidebar_system_status = (
        "Simulation ready"
        if app_mode == "Simulation"
        else st.session_state.get("live_hardware_status", "Awaiting poll")
    )
    st.html(
        f"""
<div class="sidebar-status">
  <span class="sidebar-status__dot"></span>
  System status · {escape(sidebar_system_status)}
</div>
""",
        width="stretch",
    )

hardware_profile = engine.get_hardware_profile(
    miner_model,
    custom_profile,
)

if app_mode == "Simulation" and run_clicked:
    with st.spinner("Running thermal, power, and profitability simulations..."):
        scenario_results = run_scenarios(
            miner_model,
            cooling_mode,
            off_peak_rate,
            peak_rate,
            days,
            stress_test,
            solar_generation_kw,
            custom_profile,
            winter_heating_credit,
            initial_power_w=round(
                engine.get_hardware_profile(
                    miner_model,
                    custom_profile,
                )["max_watts"]
                * wattage_target_pct
                / 100
            ),
            peak_power_limit_w=round(
                engine.get_hardware_profile(
                    miner_model,
                    custom_profile,
                )["max_watts"]
                * peak_throttle_pct
                / 100
            ),
            ambient_temperatures_c=weather_data["temperatures_c"],
        )
        st.session_state["scenario_results"] = scenario_results
        st.session_state["market_data"] = scenario_results["market"]

if app_mode == "Live Hardware" and (
    poll_clicked or live_hardware_refresh_count > 0
):
    try:
        live_telemetry = poll_live_hardware(miner_model, custom_profile)
    except engine.HardwareConnectionError as exc:
        st.session_state["live_hardware_status"] = "Offline"
        st.error(str(exc))
    else:
        st.success("Live hardware status received")
        st.session_state["live_hardware_status"] = "Online"
        live_status = pd.DataFrame([asdict(live_telemetry)])
        st.dataframe(
            live_status,
            hide_index=True,
            width="stretch",
            height=120,
            column_config={
                "timestamp": st.column_config.DatetimeColumn(
                    "Timestamp",
                    format="HH:mm:ss",
                    width="medium",
                ),
                "hashrate_ths": st.column_config.NumberColumn(
                    "Hashrate (TH/s)",
                    format="%.2f",
                    width="small",
                ),
                "chip_temp_c": st.column_config.NumberColumn(
                    "Chip Temp (°C)",
                    format="%.1f",
                    width="small",
                ),
                "ambient_temp_c": st.column_config.NumberColumn(
                    "Ambient (°C)",
                    format="%.1f",
                    width="small",
                ),
                "compute_power_w": st.column_config.NumberColumn(
                    "Compute (W)",
                    format="%d",
                    width="small",
                ),
                "cooling_power_w": st.column_config.NumberColumn(
                    "Cooling (W)",
                    format="%.1f",
                    width="small",
                ),
                "total_power_w": st.column_config.NumberColumn(
                    "Total (W)",
                    format="%.1f",
                    width="small",
                ),
                "efficiency_j_th": st.column_config.NumberColumn(
                    "Efficiency (J/TH)",
                    format="%.2f",
                    width="small",
                ),
                "interval_idx": st.column_config.NumberColumn(
                    "Interval",
                    format="%d",
                    width="small",
                ),
            },
        )

results = st.session_state.get("scenario_results")
market_data = st.session_state.get(
    "market_data",
    {
        "bitcoin_price_usd": engine.FALLBACK_BTC_PRICE_USD,
        "source": "fallback",
    },
)

status_target_w = (
    max(item.power_target_w for item in results["auto"].history)
    if results
    else (
        custom_profile["max_watts"]
        if custom_profile
        else engine.HARDWARE_PRESETS[miner_model]["max_watts"]
    )
)
status_limit_w = engine.get_circuit_continuous_limit(circuit_breaker)
status_breaker_load = status_target_w / status_limit_w * 100
hardware_status = (
    "Simulation"
    if app_mode == "Simulation"
    else st.session_state.get("live_hardware_status", "Awaiting poll")
)
if selected_page == "Dashboard":
    render_dashboard(
        results,
        market_data,
        hardware_profile,
        miner_model,
        hardware_status,
        status_breaker_load,
        app_mode,
    )

if selected_page == "Analytics" and app_mode == "Simulation" and results:
    auto = results["auto"]
    stock = results["stock"]
    air = results["air"]
    liquid = results["liquid"]
    comparison = engine.calculate_hosting_comparison(
        auto,
        hosting_rate_usd_per_kwh=hosting_rate,
    )

    winning_target_w = max(
        item.power_target_w for item in auto.history
    )
    circuit_warning = engine.get_circuit_safety_warning(
        winning_target_w,
        circuit_breaker,
    )
    if circuit_warning:
        st.warning(circuit_warning)
    else:
        st.success(
            f"{winning_target_w:,}W stays within the 80% continuous-load "
            f"limit for {circuit_breaker}."
        )

    metric_columns = st.columns(4)
    profit_delta = (
        auto.effective_net_profit_usd - stock.effective_net_profit_usd
    )
    power_delta = (
        auto.total_power_saved_kwh - stock.total_power_saved_kwh
    )
    temp_delta = stock.peak_chip_temp_c - auto.peak_chip_temp_c
    break_even_delta = None
    if auto.break_even_days is not None and stock.break_even_days is not None:
        break_even_delta = stock.break_even_days - auto.break_even_days

    metric_columns[0].metric(
        "Total Net Profit",
        f"${auto.effective_net_profit_usd:,.2f}",
        delta=f"${profit_delta:+,.2f}",
    )
    metric_columns[1].metric(
        "Power Saved vs. Stock",
        f"{auto.total_power_saved_kwh:,.1f} kWh",
        delta=f"{power_delta:+,.1f} kWh",
    )
    metric_columns[2].metric(
        "Peak Chip Temp",
        f"{auto.peak_chip_temp_c:.1f} °C",
        delta=f"{temp_delta:+,.1f} °C cooler",
    )
    metric_columns[3].metric(
        "Estimated Break-Even",
        (
            f"{auto.break_even_days:.1f} days"
            if auto.break_even_days is not None
            else "Not reached"
        ),
        delta=(
            f"{break_even_delta:+,.1f} days"
            if break_even_delta is not None
            else "N/A"
        ),
    )

    gauge_col1, gauge_col2 = st.columns(2)
    with gauge_col1:
        st.plotly_chart(
            build_temperature_gauge(auto.peak_chip_temp_c),
            width="stretch",
            config={"displayModeBar": False},
        )
    with gauge_col2:
        st.plotly_chart(
            build_breaker_gauge(status_breaker_load),
            width="stretch",
            config={"displayModeBar": False},
        )

    st.subheader("12-Month Home vs. Hosted Comparison")
    home_col, hosted_col = st.columns(2)
    home_col.metric(
        "Home TOU Net Profit",
        f"${comparison.home_annual_net_usd:,.2f}",
    )
    hosted_col.metric(
        "Hosted Facility Net Profit",
        f"${comparison.hosted_annual_net_usd:,.2f}",
    )
    st.plotly_chart(
        build_hosting_comparison_chart(comparison),
        width="stretch",
        config={"displayModeBar": False},
    )
    st.caption(
        f"Hosted estimate uses {comparison.hosting_uptime:.0%} uptime "
        f"at ${comparison.hosting_rate_usd_per_kwh:.3f}/kWh; "
        f"home cooling cost is ${comparison.home_cooling_cost_usd:.2f}."
    )

    profit_tab, profile_tab, cooling_tab, hardware_tab = st.tabs(
        [
            "Cumulative Net Profit",
            "24-Hour Scaling",
            "Cooling & Thermal",
            "Hardware Export",
        ]
    )
    with profit_tab:
        st.plotly_chart(
            build_cumulative_profit_chart(auto, stock),
            width="stretch",
            config={"displayModeBar": False},
        )
    with profile_tab:
        st.plotly_chart(
            build_daily_profile_chart(auto),
            width="stretch",
            config={"displayModeBar": False},
        )
    with cooling_tab:
        st.html(
            build_cooling_schematic_svg(
                auto.peak_chip_temp_c,
                cooling_mode,
            ),
            width="stretch",
        )
        st.plotly_chart(
            build_cooling_roi_chart(air, liquid),
            width="stretch",
            config={"displayModeBar": False},
        )

    with hardware_tab:
        winning_settings = engine.get_winning_auto_tuned_settings(auto)
        st.subheader("Winning Auto-Tuned Settings")
        st.json(winning_settings)
        st.caption(
            "Replace placeholder pool, wallet, IP, and token values before "
            "using either export with physical hardware."
        )
        st.code(
            engine.build_braiins_os_toml(auto),
            language="toml",
        )
        st.code(
            engine.build_live_controller_script(auto),
            language="python",
        )

    st.subheader("Interactive Tuning Log")
    tuning_log = build_tuning_log(auto)
    st.dataframe(
        tuning_log,
        hide_index=True,
        width="stretch",
        height=420,
        row_height=34,
        column_order=[
            "Batch",
            "Action",
            "Power Target (W)",
            "Hashrate (TH/s)",
            "Efficiency (J/TH)",
            "Net Profit ($)",
            "Chip Temp (°C)",
        ],
        column_config={
            "Batch": st.column_config.NumberColumn(
                "Batch",
                format="%d",
                width="small",
            ),
            "Action": st.column_config.TextColumn(
                "Action",
                width="small",
            ),
            "Power Target (W)": st.column_config.NumberColumn(
                "Power (W)",
                format="%d",
                width="small",
            ),
            "Hashrate (TH/s)": st.column_config.NumberColumn(
                "Hashrate",
                format="%.2f",
                width="small",
            ),
            "Efficiency (J/TH)": st.column_config.ProgressColumn(
                "Efficiency",
                help="Lower is better",
                min_value=0,
                max_value=50,
                format="%.2f",
                width="small",
            ),
            "Net Profit ($)": st.column_config.ProgressColumn(
                "Net Profit",
                min_value=min(0.0, tuning_log["Net Profit ($)"].min()),
                max_value=max(0.0, tuning_log["Net Profit ($)"].max()),
                format="$%.2f",
                width="small",
            ),
            "Chip Temp (°C)": st.column_config.NumberColumn(
                "Chip Temp",
                format="%.1f",
                width="small",
            ),
        },
    )

    st.download_button(
        "Download Summary CSV",
        data=build_summary_csv(auto, stock).encode("utf-8"),
        file_name="high_density_compute_summary.csv",
        mime="text/csv",
    )
elif selected_page == "Analytics" and app_mode == "Simulation":
    st.info("Configure the simulation in the sidebar and click Run Simulation.")

if selected_page == "Mining" and app_mode == "Simulation" and results:
    auto = results["auto"]
    st.subheader("Mining Performance")
    st.plotly_chart(
        build_daily_profile_chart(auto),
        width="stretch",
        config={"displayModeBar": False},
    )
    st.html(
        build_cooling_schematic_svg(
            auto.peak_chip_temp_c,
            cooling_mode,
        ),
        width="stretch",
    )
elif selected_page == "Mining":
    st.info("Run a simulation to view mining and thermal telemetry.")

if selected_page == "Hardware":
    st.subheader("Hardware Overview")
    st.html(
        build_hardware_overview_html_ui(
            miner_model,
            hardware_profile,
            hardware_status,
        ),
        width="stretch",
    )
    if app_mode == "Simulation" and results:
        auto = results["auto"]
        st.subheader("Deployment Exports")
        st.code(
            engine.build_braiins_os_toml(auto),
            language="toml",
        )
        st.code(
            engine.build_live_controller_script(auto),
            language="python",
        )
    else:
        st.info("Run a simulation to generate deployment exports.")

if selected_page == "Settings":
    st.subheader("Settings")
    st.write(
        "Personal defaults are stored in `profiles.json` and can be edited "
        "from the sidebar."
    )
    st.json(
        {
            "utility_rates": {
                "off_peak": off_peak_rate,
                "peak": peak_rate,
            },
            "circuit_breaker": circuit_breaker,
            "favorite_miner": miner_model,
        }
    )

if selected_page == "Support":
    st.subheader("Support")
    st.write(
        "The dashboard runs simulation-only by default. Live hardware "
        "polling requires a configured Braiins/LuxOS endpoint and API token."
    )
    st.caption(
        f"Fresno weather source: {weather_data['source']}"
        + (
            f" ({weather_data['error']})"
            if weather_data.get("error")
            else ""
        )
    )
