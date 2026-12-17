"""Reusable HTML components for the premium mining dashboard."""

from __future__ import annotations

from html import escape
from typing import Any, Dict, Optional

import engine


def build_kpi_icon_html(icon: str) -> str:
    icons = {
        "profit": "↗",
        "hashrate": "▦",
        "earned": "₿",
        "uptime": "◷",
    }
    return (
        '<span class="kpi-icon" aria-hidden="true">'
        f'{icons.get(icon, icons["profit"])}</span>'
    )


def build_header_html(
    miner_model: str,
    bitcoin_price_usd: float,
    market_source: str,
    app_mode: str = "Simulation",
) -> str:
    mode_label = (
        "LIVE HARDWARE"
        if app_mode == "Live Hardware"
        else "SIMULATION"
    )
    return f"""
<div class="premium-header">
  <div>
    <span class="premium-header__eyebrow">Bitcoin mining operations</span>
    <h1>ASIC Mining Control Center</h1>
    <p>Operational overview · {escape(miner_model)}</p>
  </div>
  <div class="live-status">
    <span class="live-status__dot"></span>
    {mode_label} · BTC ${bitcoin_price_usd:,.0f} · {escape(market_source.title())}
  </div>
</div>
"""


def build_hardware_overview_html(
    miner_model: str,
    profile: Dict[str, Any],
    hardware_status: str,
) -> str:
    title = {
        "Antminer S21 (200 TH/s, 3500W)": "Antminer S21",
        "Antminer S19k Pro (120 TH/s, 2760W)": "Antminer S19k Pro",
        "Bitaxe Supra Home Unit (0.7 TH/s, 15W)": "Bitaxe Supra",
    }.get(miner_model, "Custom ASIC")
    status_class = (
        "status-pill"
        if hardware_status in {"Online", "Simulation"}
        else "status-pill status-pill--warning"
    )
    hardware_board = (
        '<div class="hardware-board" aria-hidden="true">'
        '<i></i><i></i><i></i><i></i>'
        '<i></i><i></i><i></i><i></i>'
        '</div>'
    )
    return f"""
<div class="hardware-overview">
  <div class="hardware-overview__icon">{hardware_board}</div>
  <div>
    <div class="hardware-overview__name">
      {escape(title)}
      <span class="{status_class}">{escape(hardware_status)}</span>
    </div>
    <div class="hardware-spec"><span>Hashrate</span><strong>{profile['hashrate_ths']:g} TH/s</strong></div>
    <div class="hardware-spec"><span>Power Draw</span><strong>{profile['max_watts']:,.0f} W</strong></div>
    <div class="hardware-spec"><span>Efficiency</span><strong>{profile['base_efficiency_j_th']:g} J/TH</strong></div>
  </div>
</div>
"""


def build_activity_feed_html(
    summary: Optional[engine.SimulationSummary],
) -> str:
    if summary is None:
        events = [
            ("No activity yet", "Run a simulation to populate events"),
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
                f"{item.power_target_w:,} W · "
                f"{item.telemetry.chip_temp_c:.1f} °C",
                item.telemetry.timestamp.strftime("%H:%M"),
            )
            for item in recent
        ]
    rows = []
    for event in events:
        if len(event) == 2:
            label, detail = event
            timestamp = "WAIT"
        else:
            label, detail, timestamp = event
        rows.append(
            f"""
<div class="activity-row">
  <span class="activity-icon" aria-hidden="true">›</span>
  <span class="activity-copy">{escape(label)}<br><span class="activity-detail">{escape(detail)}</span></span>
  <span class="activity-time">{escape(timestamp)}</span>
</div>
"""
        )
    return f'<div class="activity-feed">{"".join(rows)}</div>'


def build_status_rows_html(
    hardware_status: str,
    mining_active: bool,
    cooling_normal: Optional[bool],
    circuit_safe: bool,
) -> str:
    if hardware_status == "Simulation":
        hardware_label = "Simulation Hardware"
        hardware_healthy = True
    elif hardware_status == "Online":
        hardware_label = "Hardware Online"
        hardware_healthy = True
    elif hardware_status == "Awaiting poll":
        hardware_label = "Hardware Awaiting Poll"
        hardware_healthy = False
    else:
        hardware_label = "Hardware Offline"
        hardware_healthy = False
    rows = [
        (hardware_label, hardware_healthy),
        (
            "Mining Active"
            if mining_active
            else "Mining Idle",
            mining_active,
        ),
        (
            "Cooling Awaiting"
            if cooling_normal is None
            else (
                "Cooling Normal"
                if cooling_normal
                else "Cooling Warning"
            ),
            cooling_normal is True,
        ),
        (
            "Circuit Safe"
            if circuit_safe
            else "Circuit Warning",
            circuit_safe,
        ),
    ]
    return "".join(
        f"""
<div class="system-status-row{' system-status-row--warning' if healthy else ''}">
  <span>{'✓' if healthy else '!'}</span> {escape(label)}
</div>
"""
        for label, healthy in rows
    )
