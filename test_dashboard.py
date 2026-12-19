"""Direct dashboard rendering regression tests."""

from __future__ import annotations

import unittest
from datetime import datetime

from streamlit.testing.v1 import AppTest

import engine


def dashboard_script(
    results,
    market_data,
    hardware_profile,
    miner_model,
    hardware_status,
    status_breaker_load,
    app_mode,
    live_telemetry,
    live_history,
    results_stale,
) -> None:
    from ui.pages.dashboard import render_dashboard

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
        results_stale,
    )


def build_telemetry(
    hashrate_ths: float = 100.0,
    chip_temp_c: float = 70.0,
) -> engine.MinerTelemetry:
    return engine.MinerTelemetry(
        timestamp=datetime.now(),
        hashrate_ths=hashrate_ths,
        chip_temp_c=chip_temp_c,
        ambient_temp_c=30.0,
        compute_power_w=3_000.0,
        cooling_power_w=100.0,
        total_power_w=3_100.0,
        efficiency_j_th=30.0,
        interval_idx=0,
    )


def build_summary(
    *,
    effective_profit: float,
    total_revenue: float,
    avg_hashrate: float,
    peak_temp: float = 70.0,
    include_history: bool = True,
) -> engine.SimulationSummary:
    history = []
    if include_history:
        history.append(
            engine.IntervalResult(
                telemetry=build_telemetry(),
                bitcoin_price_usd=50_000.0,
                difficulty=1e14,
                hashprice_usd_per_th_day=0.1,
                electricity_rate=0.32,
                revenue_usd=total_revenue,
                electricity_cost_usd=0.0,
                net_profit_usd=effective_profit,
                cumulative_profit_usd=effective_profit,
                power_target_w=3_000,
                tuning_action="hold",
                effective_net_profit_usd=effective_profit,
                effective_cumulative_profit_usd=effective_profit,
            )
        )
    return engine.SimulationSummary(
        miner_model="Antminer S21 (200 TH/s, 3500W)",
        cooling_type="Air Ducting",
        total_days=1,
        total_intervals=1,
        total_revenue_usd=total_revenue,
        total_electricity_cost_usd=0.0,
        total_net_profit_usd=effective_profit,
        avg_hashrate_ths=avg_hashrate,
        avg_efficiency_j_th=30.0,
        avg_chip_temp_c=peak_temp,
        peak_chip_temp_c=peak_temp,
        thermal_kills=0,
        reboots=0,
        cooldown_blocks=0,
        break_even_days=None,
        total_power_saved_kwh=0.0,
        effective_net_profit_usd=effective_profit,
        history=history,
    )


MARKET_DATA = {
    "bitcoin_price_usd": 50_000.0,
    "difficulty": 1e14,
    "source": "test",
}
HARDWARE_PROFILE = {
    "hashrate_ths": 200.0,
    "max_watts": 3_500,
    "base_efficiency_j_th": 17.5,
    "hardware_cost_usd": 5_000.0,
    "min_watts": 1_800,
}


class DashboardRenderingTests(unittest.TestCase):
    def run_dashboard(
        self,
        *,
        results,
        app_mode="Simulation",
        live_telemetry=None,
        live_history=None,
        status_breaker_load=50.0,
        results_stale=False,
    ) -> AppTest:
        at = AppTest.from_function(
            dashboard_script,
            args=(
                results,
                MARKET_DATA,
                HARDWARE_PROFILE,
                "Antminer S21 (200 TH/s, 3500W)",
                "Simulation",
                status_breaker_load,
                app_mode,
                live_telemetry,
                live_history or [],
                results_stale,
            ),
        ).run(timeout=30)
        self.assertEqual(len(at.exception), 0)
        return at

    def test_simulation_mode_with_valid_results(self) -> None:
        auto = build_summary(
            effective_profit=120.0,
            total_revenue=150.0,
            avg_hashrate=100.0,
        )
        stock = build_summary(
            effective_profit=100.0,
            total_revenue=100.0,
            avg_hashrate=90.0,
        )

        at = self.run_dashboard(results={"auto": auto, "stock": stock})

        self.assertEqual(
            [metric.value for metric in at.metric[:3]],
            ["$120.00", "100.00 TH/s", "$150.00"],
        )
        self.assertRegex(at.metric[3].value, r"^\d{2}:\d{2}:\d{2}$")
        self.assertEqual(at.metric[0].delta, "+20.00%")
        self.assertEqual(at.metric[1].delta, "+11.11%")
        self.assertEqual(at.metric[2].delta, "+50.00%")

    def test_simulation_mode_without_results(self) -> None:
        at = self.run_dashboard(results=None)

        self.assertEqual(
            [metric.value for metric in at.metric[:3]],
            ["N/A", "N/A", "N/A"],
        )
        self.assertIn(
            "Run a simulation to populate mining performance.",
            [item.value for item in at.info],
        )

    def test_live_hardware_mode_with_valid_telemetry(self) -> None:
        telemetry = build_telemetry(hashrate_ths=125.5, chip_temp_c=74.0)
        at = self.run_dashboard(
            results=None,
            app_mode="Live Hardware",
            live_telemetry=telemetry,
            live_history=[
                {
                    "timestamp": telemetry.timestamp,
                    "hashrate_ths": telemetry.hashrate_ths,
                    "chip_temp_c": telemetry.chip_temp_c,
                }
            ],
        )

        self.assertEqual(at.metric[1].value, "125.50 TH/s")
        self.assertIn("125.50 TH/s", [metric.value for metric in at.metric])
        self.assertIn("74.0 °C", [metric.value for metric in at.metric])

    def test_live_hardware_mode_without_telemetry(self) -> None:
        at = self.run_dashboard(
            results=None,
            app_mode="Live Hardware",
            live_telemetry=None,
        )

        self.assertEqual(
            [metric.value for metric in at.metric[:3]],
            ["N/A", "N/A", "N/A"],
        )
        self.assertIn(
            "Poll live hardware to populate current telemetry.",
            [item.value for item in at.info],
        )

    def test_zero_stock_values_produce_n_a_kpi_deltas(self) -> None:
        auto = build_summary(
            effective_profit=10.0,
            total_revenue=20.0,
            avg_hashrate=100.0,
        )
        stock = build_summary(
            effective_profit=0.0,
            total_revenue=0.0,
            avg_hashrate=0.0,
        )

        at = self.run_dashboard(results={"auto": auto, "stock": stock})

        self.assertEqual(at.metric[0].delta, "N/A")
        self.assertEqual(at.metric[1].delta, "N/A")
        self.assertEqual(at.metric[2].delta, "N/A")

    def test_live_mode_without_telemetry_does_not_report_circuit_warning(self) -> None:
        at = self.run_dashboard(
            results=None,
            app_mode="Live Hardware",
            live_telemetry=None,
            status_breaker_load=0.0,
        )

        html_values = [item.value for item in at.get("html")]
        self.assertFalse(
            any("Circuit Warning" in value for value in html_values)
        )

    def test_stale_results_are_clearly_marked(self) -> None:
        auto = build_summary(
            effective_profit=120.0,
            total_revenue=150.0,
            avg_hashrate=100.0,
        )
        stock = build_summary(
            effective_profit=100.0,
            total_revenue=100.0,
            avg_hashrate=90.0,
        )

        at = self.run_dashboard(
            results={"auto": auto, "stock": stock},
            results_stale=True,
        )

        warnings = [item.value for item in at.warning]
        self.assertTrue(
            any("older configuration" in warning for warning in warnings)
        )


if __name__ == "__main__":
    unittest.main()
