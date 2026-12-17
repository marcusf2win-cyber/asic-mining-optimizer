"""Reusable HTML components for the premium mining dashboard."""

from __future__ import annotations

from html import escape
from typing import Any, Dict, Optional

import engine


def build_kpi_icon_html(icon: str) -> str:
    icons = {
        "profit": """
<svg viewBox="0 0 24 24" aria-hidden="true">
  <path d="M4 19V9m5 10V5m5 14v-7m5 7V3"/>
</svg>
""",
        "hashrate": """
<svg viewBox="0 0 24 24" aria-hidden="true">
  <path d="M7 4h10l3 3v10l-3 3H7l-3-3V7z"/>
  <path d="M9 9h6v6H9zM3 9h4M3 15h4M17 9h4M17 15h4"/>
</svg>
""",
        "earned": """
<svg viewBox="0 0 24 24" aria-hidden="true">
  <circle cx="12" cy="12" r="8"/>
  <path d="M15 8.5c-.8-.7-1.8-1-3-1-1.7 0-3 1-3 2.2 0 3.6 6 1.6 6 5.1 0 1.3-1.3 2.2-3 2.2-1.3 0-2.5-.4-3.3-1.2M12 5v14"/>
</svg>
""",
        "uptime": """
<svg viewBox="0 0 24 24" aria-hidden="true">
  <circle cx="12" cy="12" r="8"/>
  <path d="M12 7v5l3 2"/>
</svg>
""",
    }
    return f'<span class="kpi-icon">{icons.get(icon, icons["profit"])}</span>'


def build_header_html(
    miner_model: str,
    bitcoin_price_usd: float,
    market_source: str,
) -> str:
    return f"""
<div class="premium-header">
  <div>
    <h1>Welcome back. Mine smarter.</h1>
    <p>ASIC control center · {escape(miner_model)}</p>
  </div>
  <div class="live-status">
    <span class="live-status__dot"></span>
    SYSTEM LIVE · BTC ${bitcoin_price_usd:,.0f} · {escape(market_source.title())}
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
    hardware_svg = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 120">
  <rect x="12" y="18" width="156" height="84" rx="8" fill="#151922" stroke="#F7931A" stroke-width="1.5"/>
  <rect x="28" y="32" width="124" height="56" rx="4" fill="#080A0E" stroke="#242B36"/>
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
  <span class="activity-icon">
    <svg viewBox="0 0 24 24" width="14" height="14" aria-hidden="true">
      <path d="M12 3v18M5 10l7-7 7 7" fill="none" stroke="currentColor" stroke-width="2"/>
    </svg>
  </span>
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
