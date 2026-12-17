"""High-Density Compute Thermal & Power Optimizer simulation engine."""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import requests
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential


APP_TITLE = "High-Density Compute Thermal & Power Optimizer"

# Safe placeholders only; never store credentials or payout secrets in source.
BTC_PAYOUT_ADDRESS = "YOUR_BTC_ADDRESS"
MINER_IP = "192.168.1.XXX"
BRAIINS_API_TOKEN = "YOUR_BRAIINS_TOKEN"

# Stratum configuration remains available for future hardware adapters.
STRATUM_CONFIG = {
    "url": "stratum+tcp://YOUR_POOL:PORT",
    "username": f"{BTC_PAYOUT_ADDRESS}.worker",
    "password": "x",
}

HARDWARE_PRESETS = {
    "Antminer S21 (200 TH/s, 3500W)": {
        "hashrate_ths": 200.0,
        "max_watts": 3500,
        "base_efficiency_j_th": 17.5,
        "hardware_cost_usd": 5_000.0,
        "min_watts": 1_800,
    },
    "Antminer S19k Pro (120 TH/s, 2760W)": {
        "hashrate_ths": 120.0,
        "max_watts": 2760,
        "base_efficiency_j_th": 23.0,
        "hardware_cost_usd": 2_500.0,
        "min_watts": 1_400,
    },
    "Bitaxe Supra Home Unit (0.7 TH/s, 15W)": {
        "hashrate_ths": 0.7,
        "max_watts": 15,
        "base_efficiency_j_th": 21.4,
        "hardware_cost_usd": 300.0,
        "min_watts": 8,
    },
}

CUSTOM_HARDWARE_LABEL = "Custom Hardware"
HARDWARE_MODEL_OPTIONS = [*HARDWARE_PRESETS, CUSTOM_HARDWARE_LABEL]

COOLING_PROFILES = {
    "Air Ducting": {
        "name": "Air Ducting",
        "thermal_resistance_c_per_kw": 8.0,
        "base_offset_c": 10.0,
        "cooling_power_factor": 0.06,
        "cooling_overhead_w": 0.0,
    },
    "Liquid Immersion": {
        "name": "Liquid Immersion",
        "thermal_resistance_c_per_kw": 2.0,
        "base_offset_c": 8.0,
        "cooling_power_factor": 0.015,
        "cooling_overhead_w": 80.0,
    },
}

OFF_PEAK_RATE = 0.32
PEAK_RATE = 0.48
PEAK_START_HOUR = 16
PEAK_END_HOUR = 21
PEAK_POWER_LIMIT_W = 1_500
POOL_FEE_PCT = 0.02
SOLAR_START_HOUR = 10
SOLAR_END_HOUR = 15

CIRCUIT_BREAKER_LIMITS = {
    "120V 15A": 1_440,
    "240V 20A": 3_840,
}

THERMAL_KILL_SWITCH_C = 85.0
HASHRATE_DROP_THRESHOLD = 0.15
COOLDOWN_SECONDS = 300
REBOOT_COOLDOWN_SECONDS = 600

INTERVAL_MINUTES = 5
INTERVALS_PER_DAY = 24 * 60 // INTERVAL_MINUTES
SIMULATION_DAYS = 30
STRESS_DAY = 15
STRESS_PRICE_DROP = 0.15

HTTP_TIMEOUT_S = 10
MEMPOOL_API = "https://mempool.space/api"
OPEN_METEO_API = "https://api.open-meteo.com/v1/forecast"
FRESNO_LATITUDE = 36.7378
FRESNO_LONGITUDE = -119.7871
FALLBACK_BTC_PRICE_USD = 47_900.0
FALLBACK_DIFFICULTY = 1.347e14
HOSTING_FACILITY_RATE = 0.075
HOSTING_UPTIME = 0.98
HOME_COOLING_COST_USD = 0.0
WINTER_MONTHS = {11, 12, 1, 2, 3}

_LIVE_MARKET_DATA: Optional[Dict[str, Any]] = None
_LAST_POWER_CHANGE_TIME: Optional[float] = None
_LAST_REBOOT_TIME: Optional[float] = None
_LAST_POWER_CHANGE_INTERVAL: Optional[int] = None
_LAST_REBOOT_INTERVAL: Optional[int] = None
_SIMULATION_RANDOM = random.Random(42)


@dataclass
class MinerTelemetry:
    timestamp: datetime
    hashrate_ths: float
    chip_temp_c: float
    ambient_temp_c: float
    compute_power_w: float
    cooling_power_w: float
    total_power_w: float
    efficiency_j_th: float
    interval_idx: int


@dataclass
class IntervalResult:
    telemetry: MinerTelemetry
    bitcoin_price_usd: float
    difficulty: float
    hashprice_usd_per_th_day: float
    electricity_rate: float
    revenue_usd: float
    electricity_cost_usd: float
    net_profit_usd: float
    cumulative_profit_usd: float
    power_target_w: int
    tuning_action: str
    is_stock_baseline: bool = False
    winter_heat_credit_usd: float = 0.0
    effective_net_profit_usd: float = 0.0
    effective_cumulative_profit_usd: float = 0.0


@dataclass
class SimulationSummary:
    miner_model: str
    cooling_type: str
    total_days: int
    total_intervals: int
    total_revenue_usd: float
    total_electricity_cost_usd: float
    total_net_profit_usd: float
    avg_hashrate_ths: float
    avg_efficiency_j_th: float
    avg_chip_temp_c: float
    peak_chip_temp_c: float
    thermal_kills: int
    reboots: int
    cooldown_blocks: int
    break_even_days: Optional[float]
    total_power_saved_kwh: float
    winter_heat_credit_usd: float = 0.0
    effective_net_profit_usd: float = 0.0
    history: List[IntervalResult] = field(default_factory=list)


@dataclass
class HostingComparison:
    home_annual_net_usd: float
    hosted_annual_net_usd: float
    home_daily_net_usd: float
    hosted_daily_net_usd: float
    hosting_rate_usd_per_kwh: float
    hosting_uptime: float
    home_cooling_cost_usd: float


@dataclass
class OptimizationResult:
    wattage_target_pct: int
    peak_throttle_pct: int
    summary: SimulationSummary


class HardwareConnectionError(RuntimeError):
    """Raised when live hardware mode cannot reach a configured miner."""


@retry(
    retry=retry_if_exception_type(requests.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4),
    reraise=True,
)
def _fetch_market_data_live() -> Dict[str, Any]:
    price_response = requests.get(
        f"{MEMPOOL_API}/v1/prices", timeout=HTTP_TIMEOUT_S
    )
    price_response.raise_for_status()
    price = float(price_response.json()["USD"])

    difficulty_response = requests.get(
        f"{MEMPOOL_API}/v1/mining/hashrate/3d", timeout=HTTP_TIMEOUT_S
    )
    difficulty_response.raise_for_status()
    difficulty = float(difficulty_response.json()["currentDifficulty"])

    if not (1_000 < price < 10_000_000):
        raise ValueError("Bitcoin price outside expected range")
    if not (1e9 < difficulty < 1e20):
        raise ValueError("Network difficulty outside expected range")
    return {
        "bitcoin_price_usd": price,
        "difficulty": difficulty,
        "source": "live",
    }


def fetch_market_data() -> Dict[str, Any]:
    """Fetch Bitcoin price and network difficulty, with automatic fallbacks."""
    fallback = {
        "bitcoin_price_usd": FALLBACK_BTC_PRICE_USD,
        "difficulty": FALLBACK_DIFFICULTY,
        "source": "fallback",
    }
    try:
        return _fetch_market_data_live()
    except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
        fallback["error"] = str(exc)
        return fallback


@retry(
    retry=retry_if_exception_type(requests.RequestException),
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=4),
    reraise=True,
)
def _fetch_open_meteo_forecast_live() -> Dict[str, Any]:
    response = requests.get(
        OPEN_METEO_API,
        params={
            "latitude": FRESNO_LATITUDE,
            "longitude": FRESNO_LONGITUDE,
            "hourly": "temperature_2m",
            "temperature_unit": "celsius",
            "forecast_days": 7,
            "timezone": "America/Los_Angeles",
        },
        timeout=HTTP_TIMEOUT_S,
    )
    response.raise_for_status()
    temperatures = response.json()["hourly"]["temperature_2m"]
    if len(temperatures) < 24:
        raise ValueError("Open-Meteo returned fewer than 24 hourly temperatures")
    parsed = [float(value) for value in temperatures]
    if not all(math.isfinite(value) for value in parsed):
        raise ValueError("Open-Meteo returned a non-finite temperature")
    return {
        "temperatures_c": parsed,
        "source": "live",
    }


def fetch_open_meteo_forecast() -> Dict[str, Any]:
    """Fetch Fresno hourly temperatures, with a deterministic offline fallback."""
    fallback_temperatures = [
        simulate_ambient_temp(hour) for hour in range(24)
    ]
    fallback = {
        "temperatures_c": fallback_temperatures,
        "source": "fallback",
    }
    try:
        return _fetch_open_meteo_forecast_live()
    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
        IndexError,
    ) as exc:
        fallback["error"] = str(exc)
        return fallback


def get_live_market_data() -> Dict[str, Any]:
    global _LIVE_MARKET_DATA
    if _LIVE_MARKET_DATA is None:
        _LIVE_MARKET_DATA = fetch_market_data()
    return _LIVE_MARKET_DATA


def hashprice_usd_per_th_day(
    bitcoin_price_usd: float,
    difficulty: float,
    reward_btc: float = 3.125,
) -> float:
    """Estimate gross USD earned per TH/s-day before pool fees."""
    blocks_per_th_day = 1e12 * 86400.0 / (max(difficulty, 1.0) * 2 ** 32)
    return blocks_per_th_day * reward_btc * bitcoin_price_usd


def build_custom_hardware_profile(
    hashrate_ths: float,
    max_watts: int,
    purchase_price_usd: float,
) -> Dict[str, Any]:
    """Create a custom hardware profile without mutating global presets."""
    if hashrate_ths <= 0:
        raise ValueError("Custom hashrate must be greater than zero")
    if max_watts <= 0:
        raise ValueError("Custom max watts must be greater than zero")
    if purchase_price_usd <= 0:
        raise ValueError("Custom purchase price must be greater than zero")

    return {
        "hashrate_ths": float(hashrate_ths),
        "max_watts": int(max_watts),
        "base_efficiency_j_th": float(max_watts) / float(hashrate_ths),
        "hardware_cost_usd": float(purchase_price_usd),
        "min_watts": max(1, int(max_watts * 0.5)),
    }


def get_hardware_profile(
    miner_model: str,
    hardware_profile: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    if miner_model == CUSTOM_HARDWARE_LABEL:
        if hardware_profile is None:
            raise ValueError("Custom Hardware requires a custom hardware profile")
        return hardware_profile
    if miner_model not in HARDWARE_PRESETS:
        raise ValueError(f"Unknown miner model: {miner_model}")
    return HARDWARE_PRESETS[miner_model]


def simulate_ambient_temp(hour: float) -> float:
    """Fresno-style 24-hour cycle: 18°C at night to 38°C in the afternoon."""
    return 28.0 + 10.0 * math.cos(2 * math.pi * (hour - 16) / 24)


def get_electricity_rate(
    hour: int,
    off_peak_rate: float = OFF_PEAK_RATE,
    peak_rate: float = PEAK_RATE,
) -> float:
    if PEAK_START_HOUR <= hour < PEAK_END_HOUR:
        return peak_rate
    return off_peak_rate


def apply_tou_power_limit(
    power_watts: int,
    hour: float,
    peak_power_limit_w: Optional[int] = None,
) -> int:
    if PEAK_START_HOUR <= hour < PEAK_END_HOUR:
        limit = (
            PEAK_POWER_LIMIT_W
            if peak_power_limit_w is None
            else peak_power_limit_w
        )
        return min(power_watts, limit)
    return power_watts


def get_circuit_continuous_limit(circuit_breaker: str) -> int:
    try:
        return CIRCUIT_BREAKER_LIMITS[circuit_breaker]
    except KeyError as exc:
        raise ValueError(f"Unknown circuit breaker: {circuit_breaker}") from exc


def get_circuit_safety_warning(
    target_watts: int,
    circuit_breaker: str,
) -> Optional[str]:
    limit = get_circuit_continuous_limit(circuit_breaker)
    if target_watts > limit:
        return (
            f"{target_watts:,}W exceeds the 80% continuous-load limit "
            f"of {limit:,}W for {circuit_breaker}."
        )
    return None


def calculate_cooling_power(compute_watts: float, cooling_type: str) -> float:
    profile = COOLING_PROFILES[cooling_type]
    return (
        compute_watts * profile["cooling_power_factor"]
        + profile["cooling_overhead_w"]
    )


def calculate_chip_efficiency(
    power_watts: float,
    ambient_temp_c: float,
    cooling_type: str,
    miner_model: str,
    hardware_profile: Optional[Dict[str, Any]] = None,
) -> Tuple[float, float, float]:
    """Return (J/TH, chip temp C, hashrate TH/s) using non-linear physics."""
    hardware = get_hardware_profile(miner_model, hardware_profile)
    cooling = COOLING_PROFILES[cooling_type]
    power_ratio = power_watts / hardware["max_watts"]
    power_kw = power_watts / 1000.0
    chip_temp = (
        ambient_temp_c
        + cooling["base_offset_c"]
        + power_kw * cooling["thermal_resistance_c_per_kw"]
    )

    load_penalty = 1.0 + 0.20 * power_ratio ** 2.2
    heat_penalty = 1.0 + 1e-4 * max(0.0, chip_temp - 50.0) ** 2
    efficiency = hardware["base_efficiency_j_th"] * load_penalty * heat_penalty
    efficiency *= _SIMULATION_RANDOM.uniform(0.995, 1.005)
    hashrate = power_watts / efficiency if efficiency > 0 else 0.0
    return efficiency, chip_temp, hashrate


def get_miner_telemetry(
    power_target_w: int,
    ambient_temp_c: float,
    cooling_type: str,
    interval_idx: int,
    miner_model: str,
    hardware_profile: Optional[Dict[str, Any]] = None,
    live_hardware: bool = False,
) -> MinerTelemetry:
    """Return simulation telemetry or poll a configured Braiins/LuxOS miner."""
    if live_hardware:
        if MINER_IP == "192.168.1.XXX" or BRAIINS_API_TOKEN == "YOUR_BRAIINS_TOKEN":
            raise HardwareConnectionError(
                "Live hardware mode is not configured. Set MINER_IP and "
                "BRAIINS_API_TOKEN in engine.py before polling a physical miner."
            )
        try:
            response = requests.get(
                f"http://{MINER_IP}:50051/api/v1/miner/stats",
                headers={"Authorization": f"Bearer {BRAIINS_API_TOKEN}"},
                timeout=HTTP_TIMEOUT_S,
            )
            response.raise_for_status()
            data = response.json()
            return MinerTelemetry(
                timestamp=datetime.now(),
                hashrate_ths=float(data["hashrate_ths"]),
                chip_temp_c=float(data["chip_temp_c"]),
                ambient_temp_c=float(data.get("ambient_temp_c", 0.0)),
                compute_power_w=float(data["compute_power_w"]),
                cooling_power_w=float(data.get("cooling_power_w", 0.0)),
                total_power_w=float(data["total_power_w"]),
                efficiency_j_th=float(data["efficiency_j_th"]),
                interval_idx=interval_idx,
            )
        except (requests.RequestException, KeyError, TypeError, ValueError) as exc:
            raise HardwareConnectionError(
                f"Unable to poll the configured miner at {MINER_IP}: {exc}"
            ) from exc

    efficiency, chip_temp, hashrate = calculate_chip_efficiency(
        power_target_w,
        ambient_temp_c,
        cooling_type,
        miner_model,
        hardware_profile,
    )
    cooling_power = calculate_cooling_power(power_target_w, cooling_type)
    total_power = power_target_w + cooling_power

    if power_target_w <= 0:
        hashrate = 0.0
        efficiency = 0.0
        total_power = 0.0

    return MinerTelemetry(
        timestamp=datetime.now() + timedelta(minutes=interval_idx * INTERVAL_MINUTES),
        hashrate_ths=hashrate,
        chip_temp_c=chip_temp,
        ambient_temp_c=ambient_temp_c,
        compute_power_w=power_target_w,
        cooling_power_w=cooling_power,
        total_power_w=total_power,
        efficiency_j_th=efficiency,
        interval_idx=interval_idx,
    )


def set_power_target(watts: int, interval_idx: Optional[int] = None) -> bool:
    """Simulation adapter. Replace this body with a firmware power-target call."""
    global _LAST_POWER_CHANGE_TIME, _LAST_POWER_CHANGE_INTERVAL
    del watts
    _LAST_POWER_CHANGE_TIME = time.time()
    _LAST_POWER_CHANGE_INTERVAL = interval_idx
    return True


def trigger_reboot(interval_idx: Optional[int] = None) -> bool:
    global _LAST_REBOOT_TIME, _LAST_REBOOT_INTERVAL
    _LAST_REBOOT_TIME = time.time()
    _LAST_REBOOT_INTERVAL = interval_idx
    return True


def reset_safety_state() -> None:
    global _LAST_POWER_CHANGE_TIME, _LAST_REBOOT_TIME
    global _LAST_POWER_CHANGE_INTERVAL, _LAST_REBOOT_INTERVAL
    _LAST_POWER_CHANGE_TIME = None
    _LAST_REBOOT_TIME = None
    _LAST_POWER_CHANGE_INTERVAL = None
    _LAST_REBOOT_INTERVAL = None


def check_cooldown(interval_idx: Optional[int] = None) -> bool:
    if interval_idx is not None:
        if _LAST_POWER_CHANGE_INTERVAL is None:
            return True
        elapsed_intervals = interval_idx - _LAST_POWER_CHANGE_INTERVAL
        return elapsed_intervals * INTERVAL_MINUTES * 60 >= COOLDOWN_SECONDS
    if _LAST_POWER_CHANGE_TIME is None:
        return True
    return time.time() - _LAST_POWER_CHANGE_TIME >= COOLDOWN_SECONDS


def check_reboot_cooldown(interval_idx: Optional[int] = None) -> bool:
    if interval_idx is not None:
        if _LAST_REBOOT_INTERVAL is None:
            return True
        elapsed_intervals = interval_idx - _LAST_REBOOT_INTERVAL
        return (
            elapsed_intervals * INTERVAL_MINUTES * 60
            >= REBOOT_COOLDOWN_SECONDS
        )
    if _LAST_REBOOT_TIME is None:
        return True
    return time.time() - _LAST_REBOOT_TIME >= REBOOT_COOLDOWN_SECONDS


def calculate_profitability(
    hashrate_ths: float,
    total_power_w: float,
    hashprice_usd_per_th_day: float,
    electricity_rate: float,
    interval_hours: float,
    solar_generation_kw: float = 0.0,
) -> Tuple[float, float, float]:
    revenue = (
        hashrate_ths
        * hashprice_usd_per_th_day
        * interval_hours
        / 24.0
        * (1.0 - POOL_FEE_PCT)
    )
    grid_power_w = max(0.0, total_power_w - solar_generation_kw * 1000.0)
    electricity_cost = grid_power_w / 1000.0 * interval_hours * electricity_rate
    return revenue, electricity_cost, revenue - electricity_cost


def calculate_winter_heat_credit(
    total_power_w: float,
    electricity_rate: float,
    interval_hours: float,
) -> float:
    """Return electric space-heater savings for 1W miner heat = 1W offset."""
    return max(0.0, total_power_w) / 1000.0 * interval_hours * electricity_rate


def calculate_hosting_comparison(
    summary: SimulationSummary,
    hosting_rate_usd_per_kwh: float = HOSTING_FACILITY_RATE,
    hosting_uptime: float = HOSTING_UPTIME,
    home_cooling_cost_usd: float = HOME_COOLING_COST_USD,
) -> HostingComparison:
    """Compare 12-month home TOU net profit with hosted facility economics."""
    if summary.total_days <= 0 or not summary.history:
        raise ValueError("A completed simulation is required")
    if hosting_rate_usd_per_kwh <= 0:
        raise ValueError("Hosting rate must be greater than zero")
    if not 0 < hosting_uptime <= 1:
        raise ValueError("Hosting uptime must be greater than 0 and at most 1")

    interval_hours = INTERVAL_MINUTES / 60.0
    annual_revenue = (
        summary.total_revenue_usd / summary.total_days * 365 * hosting_uptime
    )
    annual_power_kwh = (
        sum(item.telemetry.total_power_w for item in summary.history)
        / 1000.0
        * interval_hours
        / summary.total_days
        * 365
        * hosting_uptime
    )
    hosted_annual_net = (
        annual_revenue
        - annual_power_kwh * hosting_rate_usd_per_kwh
    )
    home_daily_net = (
        summary.effective_net_profit_usd / summary.total_days
        - home_cooling_cost_usd
    )
    home_annual_net = home_daily_net * 365
    hosted_daily_net = hosted_annual_net / 365

    return HostingComparison(
        home_annual_net_usd=home_annual_net,
        hosted_annual_net_usd=hosted_annual_net,
        home_daily_net_usd=home_daily_net,
        hosted_daily_net_usd=hosted_daily_net,
        hosting_rate_usd_per_kwh=hosting_rate_usd_per_kwh,
        hosting_uptime=hosting_uptime,
        home_cooling_cost_usd=home_cooling_cost_usd,
    )


def auto_tune_step(
    interval_idx: int,
    history: List[IntervalResult],
    current_power: int,
    miner_model: str,
    hardware_profile: Optional[Dict[str, Any]] = None,
    solar_generation_kw: float = 0.0,
    hour: float = 0.0,
) -> Tuple[int, str]:
    """Evaluate batches every five intervals with 200W-to-25W tuning."""
    if interval_idx % 5 != 0:
        return current_power, "hold"
    if not check_cooldown(interval_idx) or not check_reboot_cooldown(interval_idx):
        return current_power, "cooldown"
    if len(history) < 2:
        return current_power, "hold"

    recent = history[-5:]
    avg_profit = sum(item.net_profit_usd for item in recent) / len(recent)
    avg_temp = sum(item.telemetry.chip_temp_c for item in recent) / len(recent)
    current_hashrate = recent[-1].telemetry.hashrate_ths
    preset = get_hardware_profile(miner_model, hardware_profile)

    if avg_temp >= THERMAL_KILL_SWITCH_C:
        set_power_target(0, interval_idx)
        return 0, "thermal_kill"

    expected_hashrate = (
        preset["hashrate_ths"] * current_power / preset["max_watts"]
    )
    if current_hashrate < expected_hashrate * (1.0 - HASHRATE_DROP_THRESHOLD):
        trigger_reboot(interval_idx)
        conservative = max(preset["min_watts"], int(current_power * 0.85))
        set_power_target(conservative, interval_idx)
        return conservative, "reboot"

    if (
        SOLAR_START_HOUR <= hour < SOLAR_END_HOUR
        and solar_generation_kw > 0
    ):
        solar_power_limit = min(
            preset["max_watts"],
            int(solar_generation_kw * 1000),
        )
        if current_power < solar_power_limit:
            next_power = min(
                solar_power_limit,
                current_power + 200,
            )
            set_power_target(next_power, interval_idx)
            return next_power, "solar"

    step = 200
    action = "coarse"
    if len(history) >= 10:
        previous = history[-10:-5]
        previous_profit = sum(item.net_profit_usd for item in previous) / len(previous)
        if abs(avg_profit - previous_profit) < 0.01:
            step = 25
            action = "fine"

    if avg_profit > 0:
        next_power = min(current_power + step, preset["max_watts"])
    else:
        next_power = max(current_power - step, preset["min_watts"])

    if avg_temp > THERMAL_KILL_SWITCH_C - 5:
        next_power = min(next_power, current_power)
    next_power = max(preset["min_watts"], min(next_power, preset["max_watts"]))

    if next_power != current_power:
        set_power_target(next_power, interval_idx)
        return next_power, action
    return current_power, "hold"


def run_simulation(
    days: int,
    cooling_type: str,
    miner_model: str,
    initial_power: Optional[int] = None,
    market_data: Optional[Dict[str, Any]] = None,
    stress_test: bool = False,
    seed: int = 42,
    is_stock_baseline: bool = False,
    off_peak_rate: float = OFF_PEAK_RATE,
    peak_rate: float = PEAK_RATE,
    solar_generation_kw: float = 0.0,
    hardware_profile: Optional[Dict[str, Any]] = None,
    winter_heating_credit: bool = False,
    peak_power_limit_w: Optional[int] = None,
    ambient_temperatures_c: Optional[List[float]] = None,
) -> SimulationSummary:
    """Run a stock and/or auto-tuned simulation through in-memory history."""
    global _SIMULATION_RANDOM
    if not 7 <= days <= 90:
        raise ValueError("Simulation days must be between 7 and 90")
    if miner_model not in HARDWARE_MODEL_OPTIONS:
        raise ValueError(f"Unknown miner model: {miner_model}")
    if cooling_type not in COOLING_PROFILES:
        raise ValueError(f"Unknown cooling mode: {cooling_type}")
    if off_peak_rate <= 0 or peak_rate <= 0:
        raise ValueError("Electricity rates must be greater than zero")
    if solar_generation_kw < 0 or solar_generation_kw > 10:
        raise ValueError("Solar generation must be between 0 and 10 kW")
    if peak_power_limit_w is not None and peak_power_limit_w <= 0:
        raise ValueError("Peak power limit must be greater than zero")
    if ambient_temperatures_c is not None and len(ambient_temperatures_c) < 24:
        raise ValueError("Ambient temperatures must contain at least 24 hours")

    _SIMULATION_RANDOM = random.Random(seed)
    reset_safety_state()
    preset = get_hardware_profile(miner_model, hardware_profile)
    power_target = preset["max_watts"] if initial_power is None else initial_power
    power_target = max(preset["min_watts"], min(power_target, preset["max_watts"]))
    market = market_data or get_live_market_data()
    bitcoin_price = float(market["bitcoin_price_usd"])
    difficulty = float(market["difficulty"])
    base_hashprice = hashprice_usd_per_th_day(bitcoin_price, difficulty)

    history: List[IntervalResult] = []
    cumulative_profit = 0.0
    cumulative_effective_profit = 0.0
    winter_heat_credit_total = 0.0
    thermal_kills = reboots = cooldown_blocks = 0
    total_intervals = days * INTERVALS_PER_DAY

    for interval_idx in range(total_intervals):
        hour = (interval_idx % INTERVALS_PER_DAY) * INTERVAL_MINUTES / 60.0
        if ambient_temperatures_c is None:
            ambient = simulate_ambient_temp(hour)
        else:
            day_idx = interval_idx // INTERVALS_PER_DAY
            forecast_days = len(ambient_temperatures_c) // 24
            forecast_day = day_idx % forecast_days
            ambient = float(
                ambient_temperatures_c[
                    forecast_day * 24 + int(hour)
                ]
            )
        power_target = apply_tou_power_limit(
            power_target,
            hour,
            peak_power_limit_w,
        )
        solar_kw = (
            solar_generation_kw
            if SOLAR_START_HOUR <= hour < SOLAR_END_HOUR
            else 0.0
        )
        if interval_idx // INTERVALS_PER_DAY >= STRESS_DAY - 1 and stress_test:
            current_hashprice = base_hashprice * (1.0 - STRESS_PRICE_DROP)
        else:
            current_hashprice = base_hashprice

        telemetry = get_miner_telemetry(
            power_target,
            ambient,
            cooling_type,
            interval_idx,
            miner_model,
            hardware_profile,
        )
        revenue, electricity_cost, net_profit = calculate_profitability(
            telemetry.hashrate_ths,
            telemetry.total_power_w,
            current_hashprice,
            get_electricity_rate(int(hour), off_peak_rate, peak_rate),
            INTERVAL_MINUTES / 60.0,
            solar_kw,
        )
        cumulative_profit += net_profit
        winter_credit = 0.0
        if winter_heating_credit and telemetry.timestamp.month in WINTER_MONTHS:
            winter_credit = calculate_winter_heat_credit(
                telemetry.total_power_w,
                get_electricity_rate(
                    int(hour), off_peak_rate, peak_rate
                ),
                INTERVAL_MINUTES / 60.0,
            )
        effective_net_profit = net_profit + winter_credit
        winter_heat_credit_total += winter_credit
        cumulative_effective_profit += effective_net_profit

        if is_stock_baseline:
            next_power, action = power_target, "hold"
        else:
            next_power, action = auto_tune_step(
                interval_idx,
                history,
                power_target,
                miner_model,
                hardware_profile,
                solar_generation_kw,
                hour,
            )
        if action == "thermal_kill":
            thermal_kills += 1
        elif action == "reboot":
            reboots += 1
        elif action == "cooldown":
            cooldown_blocks += 1

        history.append(
            IntervalResult(
                telemetry=telemetry,
                bitcoin_price_usd=bitcoin_price,
                difficulty=difficulty,
                hashprice_usd_per_th_day=current_hashprice,
                electricity_rate=get_electricity_rate(
                    int(hour), off_peak_rate, peak_rate
                ),
                revenue_usd=revenue,
                electricity_cost_usd=electricity_cost,
                net_profit_usd=net_profit,
                cumulative_profit_usd=cumulative_profit,
                power_target_w=power_target,
                tuning_action=action,
                is_stock_baseline=is_stock_baseline,
                winter_heat_credit_usd=winter_credit,
                effective_net_profit_usd=effective_net_profit,
                effective_cumulative_profit_usd=cumulative_effective_profit,
            )
        )

        power_target = next_power

    total_revenue = sum(item.revenue_usd for item in history)
    total_electricity = sum(item.electricity_cost_usd for item in history)
    avg_hashrate = sum(item.telemetry.hashrate_ths for item in history) / total_intervals
    avg_efficiency = sum(item.telemetry.efficiency_j_th for item in history) / total_intervals
    avg_temp = sum(item.telemetry.chip_temp_c for item in history) / total_intervals
    peak_temp = max(item.telemetry.chip_temp_c for item in history)
    stock_power_kwh = (
        preset["max_watts"] * total_intervals / 1000.0 * INTERVAL_MINUTES / 60.0
    )
    actual_power_kwh = (
        sum(item.telemetry.total_power_w for item in history)
        / 1000.0
        * INTERVAL_MINUTES
        / 60.0
    )
    daily_average = cumulative_profit / days
    break_even = (
        preset["hardware_cost_usd"] / daily_average
        if daily_average > 0
        else None
    )

    return SimulationSummary(
        miner_model=miner_model,
        cooling_type=cooling_type,
        total_days=days,
        total_intervals=total_intervals,
        total_revenue_usd=total_revenue,
        total_electricity_cost_usd=total_electricity,
        total_net_profit_usd=cumulative_profit,
        avg_hashrate_ths=avg_hashrate,
        avg_efficiency_j_th=avg_efficiency,
        avg_chip_temp_c=avg_temp,
        peak_chip_temp_c=peak_temp,
        thermal_kills=thermal_kills,
        reboots=reboots,
        cooldown_blocks=cooldown_blocks,
        break_even_days=break_even,
        total_power_saved_kwh=max(0.0, stock_power_kwh - actual_power_kwh),
        winter_heat_credit_usd=winter_heat_credit_total,
        effective_net_profit_usd=cumulative_effective_profit,
        history=history,
    )


def optimize_configuration(
    days: int,
    cooling_type: str,
    miner_model: str,
    market_data: Optional[Dict[str, Any]] = None,
    stress_test: bool = False,
    off_peak_rate: float = OFF_PEAK_RATE,
    peak_rate: float = PEAK_RATE,
    solar_generation_kw: float = 0.0,
    hardware_profile: Optional[Dict[str, Any]] = None,
    winter_heating_credit: bool = False,
    ambient_temperatures_c: Optional[List[float]] = None,
) -> OptimizationResult:
    """Grid-search wattage and peak throttling for the highest safe profit."""
    preset = get_hardware_profile(miner_model, hardware_profile)
    market = market_data or get_live_market_data()
    grid_days = min(days, 7)
    best: Optional[OptimizationResult] = None

    for wattage_target_pct in range(50, 101, 5):
        initial_power = max(
            preset["min_watts"],
            round(preset["max_watts"] * wattage_target_pct / 100),
        )
        for peak_throttle_pct in (50, 75, 100):
            peak_power_limit = max(
                preset["min_watts"],
                round(preset["max_watts"] * peak_throttle_pct / 100),
            )
            summary = run_simulation(
                days=grid_days,
                cooling_type=cooling_type,
                miner_model=miner_model,
                initial_power=initial_power,
                market_data=market,
                stress_test=stress_test,
                off_peak_rate=off_peak_rate,
                peak_rate=peak_rate,
                solar_generation_kw=solar_generation_kw,
                hardware_profile=hardware_profile,
                winter_heating_credit=winter_heating_credit,
                peak_power_limit_w=peak_power_limit,
                ambient_temperatures_c=ambient_temperatures_c,
            )
            if (
                summary.peak_chip_temp_c > THERMAL_KILL_SWITCH_C
                or summary.thermal_kills > 0
            ):
                continue
            candidate = OptimizationResult(
                wattage_target_pct=wattage_target_pct,
                peak_throttle_pct=peak_throttle_pct,
                summary=summary,
            )
            if (
                best is None
                or summary.effective_net_profit_usd
                > best.summary.effective_net_profit_usd
            ):
                best = candidate

    if best is None:
        raise RuntimeError(
            "No thermally safe configuration was found in the optimization grid"
        )
    return best


def get_winning_auto_tuned_settings(
    summary: SimulationSummary,
) -> Dict[str, Any]:
    """Select the interval with the highest net profit as the deployment winner."""
    if not summary.history:
        raise ValueError("Cannot export settings from an empty simulation")
    winner = max(summary.history, key=lambda item: item.net_profit_usd)
    return {
        "power_target_w": winner.power_target_w,
        "hashrate_ths": winner.telemetry.hashrate_ths,
        "efficiency_j_th": winner.telemetry.efficiency_j_th,
        "chip_temp_c": winner.telemetry.chip_temp_c,
    }


def build_braiins_os_toml(summary: SimulationSummary) -> str:
    """Return a copy-ready TOML template for the winning auto-tuned settings."""
    settings = get_winning_auto_tuned_settings(summary)
    return "\n".join(
        [
            "# High-Density Compute Thermal & Power Optimizer export",
            "# Replace placeholder pool and wallet values before deployment.",
            "",
            "[pool]",
            f'url = "{STRATUM_CONFIG["url"]}"',
            f'user = "{STRATUM_CONFIG["username"]}"',
            f'password = "{STRATUM_CONFIG["password"]}"',
            "",
            "[tuner]",
            f'power_limit_w = {settings["power_target_w"]}',
            f'expected_hashrate_ths = {settings["hashrate_ths"]:.3f}',
            f'expected_efficiency_j_th = {settings["efficiency_j_th"]:.3f}',
            f'expected_chip_temp_c = {settings["chip_temp_c"]:.2f}',
            "",
        ]
    )


def build_live_controller_script(summary: SimulationSummary) -> str:
    """Return a standalone, placeholder-only hardware controller template."""
    settings = get_winning_auto_tuned_settings(summary)
    return "\n".join(
        [
            "#!/usr/bin/env python3",
            '"""Standalone placeholder controller for the exported power target."""',
            "",
            "import requests",
            "",
            'BTC_PAYOUT_ADDRESS = "YOUR_BTC_ADDRESS"',
            'MINER_IP = "192.168.1.XXX"',
            'POOL_URL = "stratum+tcp://YOUR_POOL:PORT"',
            'BRAIINS_API_TOKEN = "YOUR_BRAIINS_TOKEN"',
            "",
            f'TARGET_WATTS = {settings["power_target_w"]}',
            "",
            "def get_miner_telemetry():",
            '    """Replace this placeholder with your firmware API telemetry call."""',
            "    response = requests.get(",
            '        f"http://{MINER_IP}:50051/api/v1/miner/stats",',
            "        headers={\"Authorization\": f\"Bearer {BRAIINS_API_TOKEN}\"},",
            "        timeout=10,",
            "    )",
            "    response.raise_for_status()",
            "    return response.json()",
            "",
            "def set_power_target(watts):",
            '    """Replace this placeholder with your firmware power-target call."""',
            "    response = requests.post(",
            '        f"http://{MINER_IP}:50051/api/v1/miner/tuner",',
            "        json={\"power_target_w\": watts},",
            "        headers={\"Authorization\": f\"Bearer {BRAIINS_API_TOKEN}\"},",
            "        timeout=10,",
            "    )",
            "    response.raise_for_status()",
            "    return response.json()",
            "",
            "if __name__ == \"__main__\":",
            "    print(f\"Targeting {TARGET_WATTS}W on {MINER_IP}\")",
            "    set_power_target(TARGET_WATTS)",
            "",
        ]
    )


# Braiins OS / LuxOS HTTP API templates (commented, not executed):
# LuxOS:
# response = requests.get(
#     f"http://{MINER_IP}/cgi-bin/luci/admin/...",
#     auth=(LUXOS_USERNAME, LUXOS_PASSWORD),
#     timeout=10,
# )
# Braiins OS+:
# response = requests.post(
#     f"http://{MINER_IP}:50051/api/v1/miner/tuner",
#     json={"power_target_w": watts},
#     headers={"Authorization": "Bearer YOUR_BRAIINS_TOKEN"},
#     timeout=10,
# )
