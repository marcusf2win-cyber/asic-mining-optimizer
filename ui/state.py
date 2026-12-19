"""Session-state, profile, preset, and query-parameter helpers."""

from __future__ import annotations

import hashlib
import json
import math
import time
from pathlib import Path
from typing import Any, Dict, Optional

import streamlit as st

import engine


PROFILES_PATH = Path(__file__).parent.parent / "profiles.json"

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

SIMULATION_INPUT_KEYS = (
    "miner_model",
    "cooling_mode",
    "off_peak_rate",
    "peak_rate",
    "days",
    "stress_test",
    "solar_generation_kw",
    "winter_heating_credit",
    "wattage_target_pct",
    "peak_throttle_pct",
)

CUSTOM_HARDWARE_INPUT_KEYS = (
    "custom_hashrate",
    "custom_max_watts",
    "custom_purchase_price",
)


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


def normalize_market_data(market_data: Any) -> Dict[str, Any]:
    """Validate and normalize the market snapshot used by calculations."""
    if not isinstance(market_data, dict):
        raise ValueError("Market data is unavailable")
    try:
        normalized = {
            "bitcoin_price_usd": float(
                market_data["bitcoin_price_usd"]
            ),
            "difficulty": float(market_data["difficulty"]),
            "source": market_data["source"],
        }
    except (KeyError, TypeError, ValueError) as exc:
        raise ValueError(
            "Market data must include bitcoin_price_usd, difficulty, and source"
        ) from exc
    if not all(
        math.isfinite(normalized[key]) and normalized[key] > 0
        for key in ("bitcoin_price_usd", "difficulty")
    ):
        raise ValueError(
            "Market data values must be finite and greater than zero"
        )
    if not isinstance(normalized["source"], str):
        raise ValueError("Market data source must be a string")
    return normalized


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


def set_session_default(key: str, value: Any) -> None:
    st.session_state.setdefault(key, value)


def get_dashboard_started_at() -> float:
    return st.session_state.setdefault("dashboard_started_at", time.time())


def initialize_application_state(profile_defaults: Dict[str, Any]) -> None:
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


def build_simulation_fingerprint(
    state: Dict[str, Any],
    ambient_temperatures_c: Any,
    market_data: Any,
) -> Optional[str]:
    """Return a deterministic fingerprint for materially relevant inputs."""
    if any(key not in state for key in SIMULATION_INPUT_KEYS):
        return None
    if state["miner_model"] == engine.CUSTOM_HARDWARE_LABEL:
        if any(key not in state for key in CUSTOM_HARDWARE_INPUT_KEYS):
            return None

    if not isinstance(ambient_temperatures_c, list):
        return None
    if not isinstance(market_data, dict):
        return None
    try:
        market_snapshot = {
            "bitcoin_price_usd": float(
                market_data["bitcoin_price_usd"]
            ),
            "difficulty": float(market_data["difficulty"]),
        }
        inputs = {
            key: state[key] for key in SIMULATION_INPUT_KEYS
        }
        if state["miner_model"] == engine.CUSTOM_HARDWARE_LABEL:
            inputs.update(
                {
                    key: state[key]
                    for key in CUSTOM_HARDWARE_INPUT_KEYS
                }
            )
        inputs["ambient_temperatures_c"] = ambient_temperatures_c
        inputs["market_data"] = market_snapshot
        serialized = json.dumps(
            inputs,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        )
    except (KeyError, TypeError, ValueError):
        return None
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def get_scenario_results_status(
    state: Dict[str, Any],
    fingerprint: Optional[str],
) -> tuple[Optional[Dict[str, Any]], bool]:
    """Return stored results and whether they belong to older inputs."""
    results = state.get("scenario_results")
    required_results = {"stock", "auto", "air", "liquid", "market"}
    if (
        not isinstance(results, dict)
        or not required_results.issubset(results)
    ):
        return None, False
    stored_fingerprint = state.get("scenario_results_fingerprint")
    if fingerprint is None or stored_fingerprint is None:
        return results, True
    return results, stored_fingerprint != fingerprint


def store_scenario_results(
    state: Dict[str, Any],
    results: Dict[str, Any],
    fingerprint: str,
) -> None:
    """Store completed results with the fingerprint that produced them."""
    state["scenario_results"] = results
    state["scenario_results_fingerprint"] = fingerprint


def apply_preset(preset_name: str) -> None:
    for key, value in PRESETS[preset_name].items():
        st.session_state[key] = value
    st.rerun()
