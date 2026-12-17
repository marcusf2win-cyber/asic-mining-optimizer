"""Live telemetry identity, history, and health helpers."""

from __future__ import annotations

import hashlib
import json
from typing import Any, Dict, List, Optional

import engine


LIVE_TELEMETRY_HISTORY_LIMIT = 60
CONTINUOUS_LOAD_WARNING_PCT = 80.0


def build_telemetry_identity(
    miner_model: str,
    hardware_profile: Dict[str, Any],
) -> str:
    """Return a stable identity for a miner model and hardware configuration."""
    configuration = json.dumps(
        {
            "miner_model": miner_model,
            "hardware_profile": hardware_profile,
        },
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )
    digest = hashlib.sha256(configuration.encode("utf-8")).hexdigest()
    return f"{miner_model}:{digest}"


def invalidate_live_telemetry(
    state: Dict[str, Any],
    identity: str,
) -> None:
    """Clear live telemetry when it belongs to a different configuration."""
    if state.get("live_telemetry_identity") != identity:
        state.pop("live_telemetry", None)
        state.pop("live_telemetry_identity", None)
        state.pop("live_telemetry_history", None)
        state.pop("live_hardware_status", None)
        return

    history = state.get("live_telemetry_history", [])
    state["live_telemetry_history"] = [
        reading
        for reading in history
        if reading.get("identity") == identity
    ]


def store_live_telemetry(
    state: Dict[str, Any],
    telemetry: engine.MinerTelemetry,
    identity: str,
    history_limit: int = LIVE_TELEMETRY_HISTORY_LIMIT,
) -> None:
    """Store current telemetry and append a bounded timestamped reading."""
    invalidate_live_telemetry(state, identity)
    history = state.get("live_telemetry_history", [])
    history.append(
        {
            "identity": identity,
            "timestamp": telemetry.timestamp,
            "hashrate_ths": telemetry.hashrate_ths,
            "chip_temp_c": telemetry.chip_temp_c,
            "ambient_temp_c": telemetry.ambient_temp_c,
            "compute_power_w": telemetry.compute_power_w,
            "cooling_power_w": telemetry.cooling_power_w,
            "total_power_w": telemetry.total_power_w,
            "efficiency_j_th": telemetry.efficiency_j_th,
            "interval_idx": telemetry.interval_idx,
        }
    )
    state["live_telemetry"] = telemetry
    state["live_telemetry_identity"] = identity
    state["live_telemetry_history"] = (
        history[-history_limit:] if history_limit > 0 else []
    )


def clear_live_telemetry(state: Dict[str, Any]) -> None:
    """Clear current telemetry and its bounded history."""
    state.pop("live_telemetry", None)
    state.pop("live_telemetry_identity", None)
    state.pop("live_telemetry_history", None)


def get_live_telemetry_history(
    state: Dict[str, Any],
    identity: str,
) -> List[Dict[str, Any]]:
    """Return history only when it belongs to the requested identity."""
    invalidate_live_telemetry(state, identity)
    return state.get("live_telemetry_history", [])


def derive_health_status(
    chip_temp_c: Optional[float],
    breaker_load_pct: Optional[float],
) -> str:
    """Return a status based only on existing thermal and circuit thresholds."""
    if chip_temp_c is None or breaker_load_pct is None:
        return "Awaiting telemetry"

    thermal_warning = chip_temp_c >= engine.THERMAL_KILL_SWITCH_C
    circuit_warning = breaker_load_pct > CONTINUOUS_LOAD_WARNING_PCT
    if thermal_warning and circuit_warning:
        return "Thermal & Circuit Warning"
    if thermal_warning:
        return "Thermal Warning"
    if circuit_warning:
        return "Circuit Warning"
    return "Healthy"
