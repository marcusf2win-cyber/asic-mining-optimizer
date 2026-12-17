"""Streamlit web dashboard for the High-Density Compute Thermal & Power Optimizer."""

from __future__ import annotations

import json
from dataclasses import asdict
from html import escape
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import quote

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_autorefresh import st_autorefresh
from streamlit_extras.metric_cards import style_metric_cards

import engine


PROFILES_PATH = Path(__file__).with_name("profiles.json")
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
<svg class="asic-hero__logo" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect x="8" y="8" width="48" height="48" rx="12" fill="#161B22" stroke="#F7931A" stroke-width="3"/>
  <path d="M20 22h24v20H20z" fill="none" stroke="#00E5FF" stroke-width="2"/>
  <path d="M16 16v8M16 40v8M48 16v8M48 40v8M16 16h8M40 16h8M16 48h8M40 48h8" stroke="#F7931A" stroke-width="3" stroke-linecap="round"/>
  <path d="M33 20c-6 0-10 4-10 10s4 10 10 10c4 0 7-2 9-5l-4-2c-1 2-3 3-5 3-3 0-5-2-5-6s2-6 5-6c2 0 4 1 5 3l4-2c-2-3-5-5-9-5z" fill="#F7931A"/>
  <circle cx="32" cy="30" r="3" fill="#00E5FF"/>
</svg>
""".strip()

INDUSTRIAL_CSS = """
<style>
:root { color-scheme: dark; }
.stApp {
  background: #0E1117;
  color: #F0F6FC;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, sans-serif;
}
header[data-testid="stHeader"], footer[data-testid="stFooter"], #MainMenu {
  visibility: hidden;
}
[data-testid="stSidebar"] {
  background: #0E1117;
  border-right: 1px solid #30363D;
}
[data-testid="stSidebar"] > div {
  padding-top: 1.25rem;
}
[data-testid="stMetric"] {
  background: rgba(22, 27, 34, 0.92);
  border: 1px solid #30363D;
  border-left: 3px solid #F7931A;
  border-radius: 14px;
  box-shadow: 0 10px 28px rgba(0, 0, 0, 0.28);
  backdrop-filter: blur(12px);
}
[data-testid="stExpander"] {
  background: #161B22;
  border: 1px solid #30363D;
  border-radius: 14px;
  overflow: hidden;
}
.stButton > button, .stDownloadButton > button {
  border: 1px solid #30363D;
  border-radius: 10px;
  background: #161B22;
  color: #F0F6FC;
  font-weight: 650;
  transition: border-color .2s ease, box-shadow .2s ease, transform .2s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #00E5FF;
  box-shadow: 0 0 18px rgba(0, 229, 255, .18);
  transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
  background: linear-gradient(135deg, #F7931A, #D97600);
  border-color: #F7931A;
  color: #0E1117;
}
button[data-baseweb="tab"] {
  border-radius: 10px 10px 0 0;
  color: #8B949E;
  font-weight: 650;
}
button[data-baseweb="tab"][aria-selected="true"] {
  color: #00E5FF;
  border-bottom-color: #00E5FF;
}
.asic-hero {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 24px;
  padding: 22px 26px;
  margin: 10px 0 22px;
  border: 1px solid #30363D;
  border-radius: 18px;
  background:
    radial-gradient(circle at 90% 10%, rgba(0,229,255,.12), transparent 30%),
    linear-gradient(135deg, rgba(22,27,34,.98), rgba(14,17,23,.96));
  box-shadow: 0 16px 44px rgba(0,0,0,.32);
}
.asic-hero__brand, .asic-hero__pills {
  display: flex;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
}
.asic-hero__logo { width: 68px; height: 68px; }
.asic-hero h1 {
  margin: 0;
  color: #F0F6FC;
  font-size: clamp(24px, 3vw, 38px);
  letter-spacing: .04em;
}
.asic-hero p { margin: 4px 0 0; color: #8B949E; }
.asic-pill {
  padding: 8px 12px;
  border: 1px solid #30363D;
  border-radius: 999px;
  background: #0E1117;
  color: #F0F6FC;
  font-size: 13px;
  box-shadow: 0 0 14px rgba(0,229,255,.10);
}
.asic-pill strong { color: #00E5FF; }
.asic-pill--warning strong { color: #F7931A; }
.hardware-card {
  display: grid;
  grid-template-columns: 180px 1fr;
  gap: 24px;
  align-items: center;
  padding: 22px;
  margin: 12px 0 22px;
  border: 1px solid #30363D;
  border-radius: 18px;
  background: linear-gradient(135deg, #161B22, #0E1117);
  box-shadow: 0 14px 34px rgba(0,0,0,.28);
}
.hardware-card__icon { width: 100%; max-height: 150px; }
.hardware-card h2 { margin: 0 0 8px; color: #F0F6FC; }
.hardware-card__badges { display:flex; gap:10px; flex-wrap:wrap; margin-bottom:16px; }
.hardware-card__badge {
  padding: 6px 10px;
  border: 1px solid #30363D;
  border-radius: 8px;
  background: #0E1117;
  color: #00E5FF;
  font-weight: 700;
}
.hardware-card__badge--orange { color:#F7931A; }
.hardware-card__bar {
  height: 10px;
  overflow: hidden;
  border-radius: 999px;
  background: #30363D;
}
.hardware-card__bar span {
  display:block;
  height:100%;
  border-radius:999px;
  background: linear-gradient(90deg,#00E5FF,#F7931A);
  box-shadow:0 0 14px rgba(0,229,255,.35);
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
        font={"color": "#FAFAFA"},
    )
    return figure


def svg_data_uri(svg: str) -> str:
    return f"data:image/svg+xml,{quote(svg, safe='')}"


def build_hero_banner_html(
    bitcoin_price_usd: float,
    cooling_mode: str,
    circuit_status: str,
) -> str:
    status_class = (
        "asic-pill"
        if circuit_status == "Safe"
        else "asic-pill asic-pill--warning"
    )
    return f"""
<div class="asic-hero">
  <div class="asic-hero__brand">
    {BRAND_LOGO_SVG}
    <div>
      <h1>ASIC OPTIMIZER</h1>
      <p>Industrial thermal, power, and profitability control center</p>
    </div>
  </div>
  <div class="asic-hero__pills">
    <span class="asic-pill">BTC <strong>${bitcoin_price_usd:,.0f}</strong></span>
    <span class="asic-pill">Cooling <strong>{escape(cooling_mode)}</strong></span>
    <span class="{status_class}">Circuit <strong>{escape(circuit_status)}</strong></span>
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
  <defs>
    <linearGradient id="board" x1="0" x2="1">
      <stop stop-color="#161B22"/><stop offset="1" stop-color="#30363D"/>
    </linearGradient>
  </defs>
  <rect x="18" y="18" width="204" height="114" rx="14" fill="url(#board)" stroke="#30363D" stroke-width="3"/>
  <rect x="40" y="38" width="160" height="72" rx="8" fill="#0E1117" stroke="#00E5FF" stroke-width="2"/>
  <g fill="#F7931A">
    <rect x="54" y="52" width="28" height="18" rx="3"/>
    <rect x="90" y="52" width="28" height="18" rx="3"/>
    <rect x="126" y="52" width="28" height="18" rx="3"/>
    <rect x="162" y="52" width="24" height="18" rx="3"/>
    <rect x="54" y="78" width="28" height="18" rx="3"/>
    <rect x="90" y="78" width="28" height="18" rx="3"/>
    <rect x="126" y="78" width="28" height="18" rx="3"/>
    <rect x="162" y="78" width="24" height="18" rx="3"/>
  </g>
  <g stroke="#F7931A" stroke-width="4" stroke-linecap="round">
    <path d="M28 30h12M28 120h12M200 30h12M200 120h12"/>
  </g>
  <circle cx="120" cy="64" r="10" fill="#00E5FF" opacity=".85"/>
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
    if peak_chip_temp_c < 65:
        arrow_color = "#00E5FF"
        thermal_label = "COOL"
    elif peak_chip_temp_c <= 78:
        arrow_color = "#F7931A"
        thermal_label = "WARM"
    else:
        arrow_color = "#FF4D4D"
        thermal_label = "HOT"
    exhaust_label = (
        "LIQUID RADIATOR"
        if cooling_mode == "Liquid Immersion"
        else "HOT EXHAUST"
    )
    return f"""
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 260">
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M0 0L10 5L0 10z" fill="{arrow_color}"/>
    </marker>
    <filter id="glow"><feGaussianBlur stdDeviation="4" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
  </defs>
  <rect x="10" y="10" width="880" height="240" rx="18" fill="#161B22" stroke="#30363D" stroke-width="2"/>
  <g fill="#0E1117" stroke="#30363D" stroke-width="2">
    <rect x="55" y="74" width="175" height="112" rx="14"/>
    <rect x="360" y="74" width="180" height="112" rx="14"/>
    <rect x="670" y="74" width="175" height="112" rx="14"/>
  </g>
  <path d="M230 130H350" stroke="#00E5FF" stroke-width="7" marker-end="url(#arrow)" filter="url(#glow)"/>
  <path d="M540 130H660" stroke="{arrow_color}" stroke-width="7" marker-end="url(#arrow)" filter="url(#glow)"/>
  <g fill="#F0F6FC" font-family="ui-sans-serif,system-ui" text-anchor="middle">
    <text x="142" y="122" font-size="18" font-weight="700">COLD INTAKE</text>
    <text x="142" y="148" font-size="13" fill="#8B949E">Ambient airflow</text>
    <text x="450" y="122" font-size="18" font-weight="700">ASIC CORE</text>
    <text x="450" y="148" font-size="13" fill="#8B949E">Thermal load</text>
    <text x="757" y="122" font-size="18" font-weight="700">{exhaust_label}</text>
    <text x="757" y="148" font-size="13" fill="#8B949E">Cooling discharge</text>
  </g>
  <g transform="translate(365 212)">
    <rect width="170" height="34" rx="17" fill="#0E1117" stroke="{arrow_color}" stroke-width="2"/>
    <text x="85" y="23" fill="{arrow_color}" font-family="ui-sans-serif,system-ui" font-size="14" font-weight="800" text-anchor="middle">
      {thermal_label} · {peak_chip_temp_c:.1f}°C
    </text>
  </g>
</svg>
"""


def build_cumulative_profit_chart(
    auto: engine.SimulationSummary,
    stock: engine.SimulationSummary,
) -> go.Figure:
    figure = go.Figure()
    for label, summary in (("AI Auto-Tuned", auto), ("Stock Unoptimized", stock)):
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
            )
        )
    figure.update_layout(
        title="Cumulative Net Profit",
        xaxis_title="Simulation Day",
        yaxis_title="Net Profit (USD)",
        hovermode="x unified",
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
            line={"color": "#2563eb"},
        )
    )
    figure.add_trace(
        go.Scatter(
            x=hours,
            y=[item.telemetry.ambient_temp_c for item in day_history],
            mode="lines",
            name="Ambient Temperature",
            line={"color": "#16a34a"},
            yaxis="y2",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=hours,
            y=[item.telemetry.chip_temp_c for item in day_history],
            mode="lines",
            name="Chip Temperature",
            line={"color": "#dc2626"},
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
            marker_color=["#2563eb", "#0891b2"],
        )
    )
    figure.update_layout(
        title="Air Cooling vs. Liquid Immersion Net Profit",
        xaxis_title="Cooling Mode",
        yaxis_title="Net Profit (USD)",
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
                marker_color=["#16a34a", "#2563eb"],
            )
        ]
    )
    figure.update_layout(
        title="12-Month Net Profit Comparison",
        xaxis_title="Setup",
        yaxis_title="Net Profit (USD)",
    )
    return apply_dark_theme(figure)


def build_temperature_gauge(peak_temp_c: float) -> go.Figure:
    figure = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=peak_temp_c,
            number={"suffix": "°C", "font": {"color": "#FAFAFA"}},
            title={"text": "Peak Chip Temp", "font": {"color": "#FAFAFA"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#FAFAFA"},
                "bar": {"color": "#F7931A"},
                "steps": [
                    {"range": [0, 70], "color": "#16A34A"},
                    {"range": [70, 85], "color": "#EAB308"},
                    {"range": [85, 100], "color": "#DC2626"},
                ],
                "threshold": {
                    "line": {"color": "#DC2626", "width": 4},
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
            number={"suffix": "%", "font": {"color": "#FAFAFA"}},
            title={"text": "Breaker Load", "font": {"color": "#FAFAFA"}},
            gauge={
                "axis": {"range": [0, 100], "tickcolor": "#FAFAFA"},
                "bar": {"color": "#F7931A"},
                "steps": [
                    {"range": [0, 80], "color": "#16A34A"},
                    {"range": [80, 100], "color": "#DC2626"},
                ],
                "threshold": {
                    "line": {"color": "#DC2626", "width": 4},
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
    page_icon="⚡",
    layout="wide",
)
st.html(INDUSTRIAL_CSS, width="stretch")
st.logo(
    image=svg_data_uri(BRAND_LOGO_SVG),
    size="medium",
)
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
hero_results = st.session_state.get("scenario_results")
hero_market_data = st.session_state.get(
    "market_data",
    {
        "bitcoin_price_usd": engine.FALLBACK_BTC_PRICE_USD,
        "source": "fallback",
    },
)
hero_miner_model = st.session_state["miner_model"]
hero_custom_profile = None
if hero_miner_model == engine.CUSTOM_HARDWARE_LABEL:
    hero_custom_profile = engine.build_custom_hardware_profile(
        st.session_state["custom_hashrate"],
        st.session_state["custom_max_watts"],
        st.session_state["custom_purchase_price"],
    )
hero_profile = engine.get_hardware_profile(
    hero_miner_model,
    hero_custom_profile,
)
hero_target_w = (
    max(item.power_target_w for item in hero_results["auto"].history)
    if hero_results
    else round(
        hero_profile["max_watts"]
        * st.session_state["wattage_target_pct"]
        / 100
    )
)
hero_limit_w = engine.get_circuit_continuous_limit(
    st.session_state["circuit_breaker"]
)
hero_circuit_status = (
    "Safe"
    if hero_target_w / hero_limit_w * 100 <= 80
    else "Warning"
)
st.html(
    build_hero_banner_html(
        hero_market_data["bitcoin_price_usd"],
        st.session_state["cooling_mode"],
        hero_circuit_status,
    ),
    width="stretch",
)
auto_optimize_clicked = st.button(
    "🚀 Auto-Optimize Everything",
    type="primary",
    width="stretch",
)
if auto_optimize_clicked:
    run_auto_optimizer(weather_data["temperatures_c"])
if st.session_state.get("auto_optimizer_result"):
    optimizer_result = st.session_state["auto_optimizer_result"]
    st.success(
        "Auto-pilot selected "
        f"{optimizer_result['wattage_target_pct']}% wattage and "
        f"{optimizer_result['peak_throttle_pct']}% peak throttle "
        f"({optimizer_result['effective_profit_usd']:+,.2f} USD, "
        f"{optimizer_result['peak_chip_temp_c']:.1f} °C peak)."
    )
st.caption(
    f"Fresno weather source: {weather_data['source']}"
    + (
        f" ({weather_data['error']})"
        if weather_data.get("error")
        else ""
    )
)

with st.sidebar:
    st.header("⚙️ Control Center")
    st.caption("One-click operating profiles")
    preset_columns = st.columns(3)
    preset_names = list(PRESETS)
    for column, preset_name in zip(preset_columns, preset_names):
        if column.button(preset_name, key=f"preset_{preset_name}", width="stretch"):
            apply_preset(preset_name)

    with st.expander("🖥️ Hardware & Circuit", expanded=True):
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

    with st.expander("⚡ Power & Solar", expanded=True):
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

    with st.expander("❄️ Cooling & Scenarios", expanded=True):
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

    with st.expander("👤 Personal Defaults (profiles.json)", expanded=False):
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
        save_profiles_clicked = st.button("💾 Save profiles.json")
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
        run_clicked = st.button("▶️ Run Simulation", type="primary")
    else:
        poll_clicked = st.button("📡 Poll Live Hardware", type="primary")
    sync_query_params()

hardware_profile = engine.get_hardware_profile(
    miner_model,
    custom_profile,
)
st.html(
    build_hardware_spec_card_html(
        miner_model,
        hardware_profile,
        wattage_target_pct,
    ),
    width="stretch",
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
        st.error(str(exc))
    else:
        st.success("Live hardware status received")
        st.json(asdict(live_telemetry))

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
status_col1, status_col2, status_col3 = st.columns(3)
status_col1.metric(
    "Live BTC Price",
    f"${market_data['bitcoin_price_usd']:,.0f}",
    market_data["source"].title(),
)
status_col2.metric("Active Cooling", cooling_mode)
status_col3.metric(
    "Breaker Load",
    f"{status_breaker_load:.0f}%",
    "Safe" if status_breaker_load <= 80 else "Warning",
    delta_color="normal" if status_breaker_load <= 80 else "inverse",
)
style_metric_cards(
    background_color="#161B22",
    border_left_color="#F7931A",
    border_color="#30363D",
    border_radius_px=14,
    box_shadow=True,
)

if app_mode == "Simulation" and results:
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
        )
    with gauge_col2:
        st.plotly_chart(
            build_breaker_gauge(status_breaker_load),
            width="stretch",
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
    )
    st.caption(
        f"Hosted estimate uses {comparison.hosting_uptime:.0%} uptime "
        f"at ${comparison.hosting_rate_usd_per_kwh:.3f}/kWh; "
        f"home cooling cost is ${comparison.home_cooling_cost_usd:.2f}."
    )

    profit_tab, profile_tab, cooling_tab, hardware_tab = st.tabs(
        [
            "📈 Cumulative Net Profit",
            "⏱️ 24-Hour Scaling",
            "❄️ Cooling & Thermal",
            "🛠️ Hardware Export",
        ]
    )
    with profit_tab:
        st.plotly_chart(
            build_cumulative_profit_chart(auto, stock),
            width="stretch",
        )
    with profile_tab:
        st.plotly_chart(build_daily_profile_chart(auto), width="stretch")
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
        column_config={
            "Efficiency (J/TH)": st.column_config.ProgressColumn(
                "Efficiency (J/TH)",
                help="Lower is better",
                min_value=0,
                max_value=50,
                format="%.2f",
            ),
            "Net Profit ($)": st.column_config.ProgressColumn(
                "Net Profit ($)",
                min_value=min(0.0, tuning_log["Net Profit ($)"].min()),
                max_value=max(0.0, tuning_log["Net Profit ($)"].max()),
                format="$%.2f",
            ),
        },
        hide_index=True,
        width="stretch",
    )

    st.download_button(
        "Download Summary CSV",
        data=build_summary_csv(auto, stock).encode("utf-8"),
        file_name="high_density_compute_summary.csv",
        mime="text/csv",
    )
elif app_mode == "Simulation":
    st.info("Configure the simulation in the sidebar and click Run Simulation.")
