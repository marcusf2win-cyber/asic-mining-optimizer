"""Streamlit web dashboard for the High-Density Compute Thermal & Power Optimizer."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any, Dict, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import engine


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
    return figure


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
    return figure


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
    return figure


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
    return figure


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
    )
    return {"stock": stock, "auto": auto, "air": air, "liquid": liquid}


st.set_page_config(
    page_title=engine.APP_TITLE,
    page_icon="⚡",
    layout="wide",
)
st.title(engine.APP_TITLE)
st.caption(
    "ASIC efficiency, thermal, and power simulation. This app does not control "
    "physical miners or connect to mining pools."
)

with st.sidebar:
    st.header("Simulation Controls")
    app_mode = st.selectbox(
        "Mode: Simulation vs. Live Hardware",
        ["Simulation", "Live Hardware"],
    )
    miner_model = st.selectbox("Miner Model", engine.HARDWARE_MODEL_OPTIONS)
    custom_profile = None
    if miner_model == engine.CUSTOM_HARDWARE_LABEL:
        custom_hashrate = st.slider(
            "Custom Hashrate (TH/s)",
            min_value=0.1,
            max_value=500.0,
            value=100.0,
            step=0.1,
        )
        custom_max_watts = st.slider(
            "Custom Max Watts",
            min_value=10,
            max_value=10_000,
            value=3_500,
            step=10,
        )
        custom_purchase_price = st.slider(
            "Custom Purchase Price ($)",
            min_value=100,
            max_value=20_000,
            value=5_000,
            step=100,
        )
        custom_profile = engine.build_custom_hardware_profile(
            custom_hashrate,
            custom_max_watts,
            custom_purchase_price,
        )
    cooling_mode = st.selectbox("Cooling Mode", list(engine.COOLING_PROFILES))
    off_peak_rate = st.slider(
        "Off-Peak Rate ($/kWh)",
        min_value=0.10,
        max_value=0.50,
        value=engine.OFF_PEAK_RATE,
        step=0.01,
    )
    peak_rate = st.slider(
        "Peak Rate ($/kWh)",
        min_value=0.20,
        max_value=0.70,
        value=engine.PEAK_RATE,
        step=0.01,
    )
    days = st.slider("Simulation Days", min_value=7, max_value=90, value=30)
    solar_generation_kw = st.slider(
        "Solar Generation (kW)",
        min_value=0.0,
        max_value=10.0,
        value=0.0,
        step=0.5,
    )
    circuit_breaker = st.selectbox(
        "Circuit Breaker",
        list(engine.CIRCUIT_BREAKER_LIMITS),
    )
    stress_test = st.toggle("15% Market Drop Stress Test (Day 15)", value=False)
    winter_heating_credit = st.toggle(
        "Winter Heating Credit (Nov–Mar)",
        value=False,
    )
    hosting_rate = st.slider(
        "Hosting Facility Rate ($/kWh)",
        min_value=0.03,
        max_value=0.15,
        value=engine.HOSTING_FACILITY_RATE,
        step=0.005,
    )
    if app_mode == "Simulation":
        run_clicked = st.button("Run Simulation", type="primary")
    else:
        poll_clicked = st.button("Poll Live Hardware", type="primary")

if app_mode == "Simulation" and run_clicked:
    with st.spinner("Running thermal, power, and profitability simulations..."):
        st.session_state["scenario_results"] = run_scenarios(
            miner_model,
            cooling_mode,
            off_peak_rate,
            peak_rate,
            days,
            stress_test,
            solar_generation_kw,
            custom_profile,
            winter_heating_credit,
        )

if app_mode == "Live Hardware" and poll_clicked:
    try:
        live_telemetry = poll_live_hardware(miner_model, custom_profile)
    except engine.HardwareConnectionError as exc:
        st.error(str(exc))
    else:
        st.success("Live hardware status received")
        st.json(asdict(live_telemetry))

results = st.session_state.get("scenario_results")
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
    metric_columns[0].metric(
        "Total Net Profit",
        f"${auto.effective_net_profit_usd:,.2f}",
    )
    metric_columns[1].metric(
        "Power Saved vs. Stock",
        f"{auto.total_power_saved_kwh:,.1f} kWh",
    )
    metric_columns[2].metric(
        "Peak Chip Temp",
        f"{auto.peak_chip_temp_c:.1f} °C",
    )
    metric_columns[3].metric(
        "Estimated Break-Even",
        (
            f"{auto.break_even_days:.1f} days"
            if auto.break_even_days is not None
            else "Not reached"
        ),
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
            "Cumulative Net Profit",
            "24-Hour Scaling",
            "Cooling ROI",
            "Hardware Export",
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

    st.download_button(
        "Download Summary CSV",
        data=build_summary_csv(auto, stock).encode("utf-8"),
        file_name="high_density_compute_summary.csv",
        mime="text/csv",
    )
elif app_mode == "Simulation":
    st.info("Configure the simulation in the sidebar and click Run Simulation.")
