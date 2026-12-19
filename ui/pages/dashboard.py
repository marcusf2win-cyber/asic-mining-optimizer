"""Dashboard page rendering and dashboard-specific orchestration."""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

import streamlit as st

import engine
from ui.charts import (
    build_live_telemetry_chart,
    build_mining_performance_chart,
    build_sparkline_chart,
    build_system_status_gauge,
)
from ui.components import (
    build_activity_feed_html,
    build_header_html,
    build_hardware_overview_html,
    build_kpi_icon_html,
    build_status_rows_html,
)
from ui.state import get_dashboard_started_at
from ui.telemetry import derive_health_status


def render_dashboard(
    results: Optional[Dict[str, engine.SimulationSummary]],
    market_data: Dict[str, Any],
    hardware_profile: Dict[str, Any],
    miner_model: str,
    hardware_status: str,
    status_breaker_load: float,
    app_mode: str,
    live_telemetry: Optional[engine.MinerTelemetry],
    live_history: List[Dict[str, Any]],
    results_stale: bool = False,
) -> None:
    auto = results["auto"] if results else None
    stock = results["stock"] if results else None
    if app_mode == "Live Hardware":
        profit = "N/A"
        hash_rate = (
            f"{live_telemetry.hashrate_ths:,.2f} TH/s"
            if live_telemetry
            else "N/A"
        )
        revenue = "N/A"
    else:
        profit = (
            f"${auto.effective_net_profit_usd:,.2f}"
            if auto
            else "N/A"
        )
        hash_rate = (
            f"{auto.avg_hashrate_ths:,.2f} TH/s"
            if auto
            else "N/A"
        )
        revenue = f"${auto.total_revenue_usd:,.2f}" if auto else "N/A"
    if results_stale:
        st.warning(
            "These simulation results were generated with an older "
            "configuration. Run Simulation to refresh them."
        )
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
    if app_mode == "Live Hardware":
        profit_delta_pct = "N/A"
        hash_delta_pct = "N/A"
        revenue_delta_pct = "N/A"
    else:
        profit_delta_pct = (
            f"{profit_delta / abs(stock.effective_net_profit_usd) * 100:+.2f}%"
            if auto and stock and stock.effective_net_profit_usd != 0
            else "N/A"
        )
        hash_delta_pct = (
            f"{hash_delta / stock.avg_hashrate_ths * 100:+.2f}%"
            if auto and stock and stock.avg_hashrate_ths != 0
            else "N/A"
        )
        revenue_delta_pct = (
            f"{revenue_delta / stock.total_revenue_usd * 100:+.2f}%"
            if auto and stock and stock.total_revenue_usd != 0
            else "N/A"
        )

    header_col, notification_col, account_col = st.columns([8, 1, 1])
    with header_col:
        st.html(
            build_header_html(
                miner_model,
                market_data["bitcoin_price_usd"],
                market_data["source"],
                app_mode,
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

    uptime_seconds = max(
        0,
        int(time.time() - get_dashboard_started_at()),
    )
    uptime_hours, remainder = divmod(uptime_seconds, 3600)
    uptime_minutes, uptime_secs = divmod(remainder, 60)
    uptime_value = f"{uptime_hours:02d}:{uptime_minutes:02d}:{uptime_secs:02d}"
    kpi_specs = [
        ("profit", "Estimated Profit", profit, profit_delta_pct, "normal"),
        ("hashrate", "Current Hashrate", hash_rate, hash_delta_pct, "normal"),
        ("earned", "Total Earned", revenue, revenue_delta_pct, "normal"),
        ("uptime", "Session Uptime", uptime_value, "live", "normal"),
    ]
    if app_mode == "Live Hardware":
        cumulative_profit = []
        cumulative_revenue = []
        hash_values = (
            [live_telemetry.hashrate_ths] if live_telemetry else []
        )
        efficiency_values = (
            [live_telemetry.efficiency_j_th] if live_telemetry else []
        )
    elif auto:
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
        cumulative_profit = []
        cumulative_revenue = []
        hash_values = []
        efficiency_values = []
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
            st.html(build_kpi_icon_html(icon), width="content")
            st.metric(
                label,
                value,
                delta=delta,
                delta_color=delta_color,
            )
            st.plotly_chart(
                build_sparkline_chart(spark),
                width="stretch",
                config={"displayModeBar": False},
                key=f"kpi_sparkline_{kpi_index}",
            )

    performance_col, status_col = st.columns([7, 3])
    with performance_col.container(border=True):
        st.markdown("#### Mining Performance")
        st.caption("Hashrate history and telemetry")
        range_label = st.pills(
            "Time range",
            ["1 hour", "24 hours", "7 days", "30 days", "All"],
            default="24 hours",
            key="performance_range",
            label_visibility="collapsed",
        )
        if app_mode == "Live Hardware" and live_telemetry:
            telemetry_col1, telemetry_col2, telemetry_col3 = st.columns(3)
            telemetry_col1.metric(
                "Live Hashrate",
                f"{live_telemetry.hashrate_ths:,.2f} TH/s",
            )
            telemetry_col2.metric(
                "Chip Temperature",
                f"{live_telemetry.chip_temp_c:.1f} °C",
            )
            telemetry_col3.metric(
                "Live Efficiency",
                f"{live_telemetry.efficiency_j_th:.2f} J/TH",
            )
            st.plotly_chart(
                build_live_telemetry_chart(live_history),
                width="stretch",
                config={"displayModeBar": False},
                key="live_telemetry_history_chart",
            )
        elif auto:
            st.plotly_chart(
                build_mining_performance_chart(auto, range_label),
                width="stretch",
                config={"displayModeBar": False},
                key="mining_performance_chart",
            )
        elif app_mode == "Live Hardware":
            st.info("Poll live hardware to populate current telemetry.")
        else:
            st.info("Run a simulation to populate mining performance.")

    with status_col.container(border=True):
        st.markdown("#### System Status")
        if app_mode == "Live Hardware":
            health_status = derive_health_status(
                live_telemetry.chip_temp_c
                if live_telemetry
                else None,
                status_breaker_load
                if live_telemetry
                else None,
            )
        elif auto:
            health_status = derive_health_status(
                auto.peak_chip_temp_c,
                status_breaker_load,
            )
        else:
            health_status = "Awaiting simulation"
        st.plotly_chart(
            build_system_status_gauge(health_status),
            width="stretch",
            config={"displayModeBar": False},
            key="system_status_gauge",
        )
        st.html(
            build_status_rows_html(
                hardware_status,
                auto is not None
                or (
                    app_mode == "Live Hardware"
                    and live_telemetry is not None
                ),
                (
                    auto.peak_chip_temp_c <= 85.0
                    if auto is not None
                    else (
                        live_telemetry.chip_temp_c <= 85.0
                        if live_telemetry is not None
                        else None
                    )
                ),
                status_breaker_load <= 80.0,
            ),
            width="stretch",
        )

    hardware_col, activity_col = st.columns(2)
    with hardware_col.container(border=True):
        st.markdown("#### Hardware Overview")
        st.html(
            build_hardware_overview_html(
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
        st.markdown("#### Recent Activity")
        st.html(build_activity_feed_html(auto), width="stretch")
