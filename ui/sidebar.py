"""Sidebar navigation, controls, profile editing, and action rendering."""

from __future__ import annotations

import json
from dataclasses import dataclass
from html import escape
from pathlib import Path
from typing import Any, Dict, Optional

import streamlit as st
from streamlit_autorefresh import st_autorefresh
from streamlit_option_menu import option_menu

import engine
from ui.state import (
    PRESETS,
    PROFILES_PATH,
    apply_preset,
    set_session_default,
    sync_query_params,
)


LOGO_PATH = Path(__file__).parent.parent / "assets" / "logo.png"


@dataclass(frozen=True)
class SidebarControls:
    selected_page: str
    app_mode: str
    miner_model: str
    custom_profile: Optional[Dict[str, Any]]
    circuit_breaker: str
    wattage_target_pct: int
    peak_throttle_pct: int
    off_peak_rate: float
    peak_rate: float
    solar_generation_kw: float
    hosting_rate: float
    cooling_mode: str
    days: int
    stress_test: bool
    winter_heating_credit: bool
    run_clicked: bool
    poll_clicked: bool
    live_hardware_refresh_count: int


def render_sidebar() -> SidebarControls:
    with st.sidebar:
        st.image(str(LOGO_PATH), width=174)
        selected_page = option_menu(
            menu_title=None,
            options=[
                "Dashboard",
                "Mining",
                "Hardware",
                "Settings",
                "Analytics",
                "Support",
            ],
            icons=[
                "grid-1x2",
                "cpu",
                "motherboard",
                "sliders",
                "graph-up",
                "headset",
            ],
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
                    "background-color": "rgba(247,147,26,.14)",
                    "color": "#F7931A",
                },
            },
            key="primary_navigation",
        )
        st.header("Control Center")
        st.caption("One-click operating profiles")
        preset_columns = st.columns(3)
        preset_names = list(PRESETS)
        for column, preset_name in zip(preset_columns, preset_names):
            if column.button(
                preset_name,
                key=f"preset_{preset_name}",
                width="stretch",
            ):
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
                except (
                    OSError,
                    json.JSONDecodeError,
                    KeyError,
                    TypeError,
                    ValueError,
                ) as exc:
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
            st.session_state["pending_auto_optimizer"] = True
            st.rerun()
        sidebar_system_status = (
            "Simulation ready"
            if app_mode == "Simulation"
            else st.session_state.get(
                "live_hardware_status",
                "Awaiting poll",
            )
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

    return SidebarControls(
        selected_page=selected_page,
        app_mode=app_mode,
        miner_model=miner_model,
        custom_profile=custom_profile,
        circuit_breaker=circuit_breaker,
        wattage_target_pct=wattage_target_pct,
        peak_throttle_pct=peak_throttle_pct,
        off_peak_rate=off_peak_rate,
        peak_rate=peak_rate,
        solar_generation_kw=solar_generation_kw,
        hosting_rate=hosting_rate,
        cooling_mode=cooling_mode,
        days=days,
        stress_test=stress_test,
        winter_heating_credit=winter_heating_credit,
        run_clicked=run_clicked,
        poll_clicked=poll_clicked,
        live_hardware_refresh_count=live_hardware_refresh_count,
    )
