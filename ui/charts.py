"""Plotly chart builders used by the premium dashboard."""

from __future__ import annotations

from typing import Any, Dict, List

import plotly.graph_objects as go

import engine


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


def build_live_telemetry_chart(
    history: List[Dict[str, Any]],
) -> go.Figure:
    timestamps = [reading["timestamp"] for reading in history]
    hash_rates = [reading["hashrate_ths"] for reading in history]
    temperatures = [reading["chip_temp_c"] for reading in history]
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=timestamps,
            y=hash_rates,
            mode="lines",
            name="Hashrate",
            line={"color": "#F7931A", "width": 2},
            fill="tozeroy",
            fillcolor="rgba(247,147,26,.12)",
        )
    )
    figure.add_trace(
        go.Scatter(
            x=timestamps,
            y=temperatures,
            mode="lines",
            name="Chip Temperature",
            line={"color": "#9299A5", "width": 1.5},
            yaxis="y2",
        )
    )
    figure.update_layout(
        height=330,
        margin={"l": 48, "r": 48, "t": 38, "b": 42},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "JetBrains Mono, monospace", "color": "#9299A5"},
        xaxis={
            "gridcolor": "rgba(255,255,255,.04)",
            "zeroline": False,
            "linecolor": "#242B36",
            "tickformat": "%H:%M",
        },
        yaxis={
            "title": "TH/s",
            "gridcolor": "rgba(255,255,255,.05)",
            "zeroline": False,
            "linecolor": "#242B36",
            "rangemode": "tozero",
        },
        yaxis2={
            "title": "°C",
            "overlaying": "y",
            "side": "right",
            "gridcolor": "rgba(255,255,255,.04)",
            "zeroline": False,
            "linecolor": "#242B36",
        },
        legend={
            "orientation": "h",
            "x": 0,
            "y": 1.08,
        },
        hovermode="x unified",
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
    multi_day = range_label in {"7d", "30d", "All"}
    tick_format = "%b %d" if multi_day else "%H:%M"
    hover_format = "%b %d %H:%M" if multi_day else "%H:%M"
    figure = go.Figure(
        go.Scatter(
            x=timestamps,
            y=hash_rates,
            mode="lines",
            line={"color": "#F7931A", "width": 2.5},
            fill="tozeroy",
            fillcolor="rgba(247,147,26,.18)",
            hovertemplate=(
                f"%{{x|{hover_format}}}<br>"
                "%{y:.2f} TH/s<extra></extra>"
            ),
        )
    )
    figure.update_layout(
        height=330,
        margin={"l": 48, "r": 18, "t": 38, "b": 42},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "JetBrains Mono, monospace", "color": "#9299A5"},
        xaxis={
            "gridcolor": "rgba(255,255,255,.04)",
            "zeroline": False,
            "linecolor": "#242B36",
            "tickformat": tick_format,
        },
        yaxis={
            "title": "TH/s",
            "gridcolor": "rgba(255,255,255,.05)",
            "zeroline": False,
            "linecolor": "#242B36",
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
                font={"color": "#080A0E", "size": 11},
                xanchor="left",
                yanchor="bottom",
            )
        ],
        showlegend=False,
    )
    return figure


def build_system_status_gauge(status: str) -> go.Figure:
    status_colors = {
        "Healthy": "#22C55E",
        "Thermal Warning": "#F7931A",
        "Circuit Warning": "#F7931A",
        "Thermal & Circuit Warning": "#F7931A",
        "Awaiting telemetry": "#9299A5",
        "Awaiting simulation": "#9299A5",
    }
    status_color = status_colors.get(status, "#9299A5")
    figure = go.Figure(
        go.Pie(
            values=[1],
            hole=0.78,
            sort=False,
            direction="clockwise",
            textinfo="none",
            hoverinfo="skip",
            marker={
                "colors": [status_color],
                "line": {"color": "#151922", "width": 0},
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
                text=(
                    f"<b>{status}</b>"
                    "<br><span style='font-size:11px'>System status</span>"
                ),
                x=0.5,
                y=0.5,
                showarrow=False,
                font={
                    "family": "JetBrains Mono, monospace",
                    "color": "#F4F5F7",
                    "size": 22,
                },
            )
        ],
    )
    return figure
