"""Streamlit web dashboard for the High-Density Compute Thermal & Power Optimizer."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from streamlit_autorefresh import st_autorefresh

import engine
from ui.components import (
    build_hardware_overview_html as build_hardware_overview_html_ui,
)
from ui.pages.dashboard import render_dashboard
from ui.sidebar import render_sidebar
from ui.state import (
    build_simulation_fingerprint,
    get_scenario_results_status,
    initialize_application_state,
    load_profile_defaults,
    normalize_market_data,
    store_scenario_results,
)
from ui.theme import PREMIUM_CSS
from ui.telemetry import (
    build_telemetry_identity,
    clear_live_telemetry,
    get_live_telemetry_history,
    invalidate_live_telemetry,
    store_live_telemetry,
)

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_weather_forecast() -> Dict[str, Any]:
    return engine.fetch_open_meteo_forecast()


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
    market_data: Optional[Dict[str, Any]] = None,
) -> Dict[str, engine.SimulationSummary]:
    if market_data is None:
        market_data = engine.get_live_market_data()
    market = normalize_market_data(market_data)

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
    market_data: Dict[str, Any],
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
            market_data=market_data,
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
            market_data,
        )

    st.session_state["wattage_target_pct"] = result.wattage_target_pct
    st.session_state["peak_throttle_pct"] = result.peak_throttle_pct
    st.session_state["app_mode"] = "Simulation"
    simulation_fingerprint = build_simulation_fingerprint(
        st.session_state,
        ambient_temperatures_c,
        market_data,
    )
    if simulation_fingerprint is None:
        st.error("Unable to store optimization: simulation inputs are incomplete")
        return
    store_scenario_results(
        st.session_state,
        scenario_results,
        simulation_fingerprint,
    )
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
initialize_application_state(profile_defaults)

weather_data = fetch_weather_forecast()
market_data = st.session_state.get("market_data")
if market_data is None:
    market_data = engine.get_live_market_data()
    st.session_state["market_data"] = market_data
try:
    market_data = normalize_market_data(market_data)
except ValueError as exc:
    st.error(f"Unable to use market data: {exc}")
    st.stop()
btc_refresh_count = st_autorefresh(
    interval=2000,
    key="btc_price_refresh",
)
if btc_refresh_count > 0:
    market_data = engine.fetch_market_data()
    st.session_state["market_data"] = market_data
    try:
        market_data = normalize_market_data(market_data)
    except ValueError as exc:
        st.error(f"Unable to use refreshed market data: {exc}")
        st.stop()
if "btc_history" not in st.session_state:
    st.session_state["btc_history"] = []
current_btc_price = market_data["bitcoin_price_usd"]
if (
    btc_refresh_count > 0
    or not st.session_state["btc_history"]
    or st.session_state["btc_history"][-1] != current_btc_price
):
    st.session_state["btc_history"].append(current_btc_price)
    st.session_state["btc_history"] = st.session_state["btc_history"][-60:]
pending_simulation_fingerprint = build_simulation_fingerprint(
    st.session_state,
    weather_data["temperatures_c"],
    market_data,
)
if st.session_state.pop("pending_auto_optimizer", False):
    if pending_simulation_fingerprint is None:
        st.error("Unable to start optimization: simulation inputs are incomplete")
    else:
        run_auto_optimizer(
            weather_data["temperatures_c"],
            market_data,
        )
sidebar = render_sidebar()
selected_page = sidebar.selected_page
app_mode = sidebar.app_mode
miner_model = sidebar.miner_model
custom_profile = sidebar.custom_profile
circuit_breaker = sidebar.circuit_breaker
wattage_target_pct = sidebar.wattage_target_pct
peak_throttle_pct = sidebar.peak_throttle_pct
off_peak_rate = sidebar.off_peak_rate
peak_rate = sidebar.peak_rate
solar_generation_kw = sidebar.solar_generation_kw
hosting_rate = sidebar.hosting_rate
cooling_mode = sidebar.cooling_mode
days = sidebar.days
stress_test = sidebar.stress_test
winter_heating_credit = sidebar.winter_heating_credit
run_clicked = sidebar.run_clicked
poll_clicked = sidebar.poll_clicked
live_hardware_refresh_count = sidebar.live_hardware_refresh_count

simulation_fingerprint = build_simulation_fingerprint(
    st.session_state,
    weather_data["temperatures_c"],
    market_data,
)

hardware_profile = engine.get_hardware_profile(
    miner_model,
    custom_profile,
)
telemetry_identity = build_telemetry_identity(
    miner_model,
    hardware_profile,
)
invalidate_live_telemetry(
    st.session_state,
    telemetry_identity,
)

if app_mode == "Simulation" and run_clicked:
    if simulation_fingerprint is None:
        st.error("Unable to run simulation: simulation inputs are incomplete")
    else:
        with st.spinner(
            "Running thermal, power, and profitability simulations..."
        ):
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
                market_data=market_data,
            )
            store_scenario_results(
                st.session_state,
                scenario_results,
                simulation_fingerprint,
            )
            st.session_state["market_data"] = scenario_results["market"]

if app_mode == "Live Hardware" and (
    poll_clicked or live_hardware_refresh_count > 0
):
    try:
        live_telemetry = poll_live_hardware(miner_model, custom_profile)
    except engine.HardwareConnectionError as exc:
        st.session_state["live_hardware_status"] = "Offline"
        clear_live_telemetry(st.session_state)
        st.error(str(exc))
    else:
        st.success("Live hardware status received")
        store_live_telemetry(
            st.session_state,
            live_telemetry,
            telemetry_identity,
        )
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

live_telemetry = st.session_state.get("live_telemetry")
live_history = get_live_telemetry_history(
    st.session_state,
    telemetry_identity,
)
scenario_results, scenario_results_stale = get_scenario_results_status(
    st.session_state,
    simulation_fingerprint,
)
results = scenario_results if app_mode == "Simulation" else None
scenario_results_stale = (
    scenario_results_stale if app_mode == "Simulation" else False
)
if scenario_results_stale and selected_page != "Dashboard":
    st.warning(
        "These simulation results were generated with an older "
        "configuration. Run Simulation to refresh them."
    )

if app_mode == "Simulation":
    status_target_w = (
        max(item.power_target_w for item in results["auto"].history)
        if results
        else (
            custom_profile["max_watts"]
            if custom_profile
            else engine.HARDWARE_PRESETS[miner_model]["max_watts"]
        )
    )
elif live_telemetry:
    status_target_w = live_telemetry.total_power_w
else:
    status_target_w = 0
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
        live_telemetry,
        live_history,
        scenario_results_stale,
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
