"""Focused UI and live telemetry stabilization tests."""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import engine
from ui.charts import build_live_telemetry_chart
from ui.components import build_status_rows_html
from ui.telemetry import (
    build_telemetry_identity,
    clear_live_telemetry,
    derive_health_status,
    get_live_telemetry_history,
    invalidate_live_telemetry,
    store_live_telemetry,
)


def build_telemetry(
    timestamp: datetime,
    hashrate_ths: float = 100.0,
    chip_temp_c: float = 70.0,
) -> engine.MinerTelemetry:
    return engine.MinerTelemetry(
        timestamp=timestamp,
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
    effective_profit: float = 10.0,
    total_revenue: float = 12.0,
) -> engine.SimulationSummary:
    telemetry = build_telemetry(datetime.now())
    interval = engine.IntervalResult(
        telemetry=telemetry,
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
    return engine.SimulationSummary(
        miner_model="Antminer S21 (200 TH/s, 3500W)",
        cooling_type="Air Ducting",
        total_days=1,
        total_intervals=1,
        total_revenue_usd=total_revenue,
        total_electricity_cost_usd=0.0,
        total_net_profit_usd=effective_profit,
        avg_hashrate_ths=100.0,
        avg_efficiency_j_th=30.0,
        avg_chip_temp_c=70.0,
        peak_chip_temp_c=70.0,
        thermal_kills=0,
        reboots=0,
        cooldown_blocks=0,
        break_even_days=None,
        total_power_saved_kwh=0.0,
        effective_net_profit_usd=effective_profit,
        history=[interval],
    )


def click_button(at: AppTest, label: str) -> None:
    for button in at.button:
        if button.label == label:
            button.click().run(timeout=180)
            return
    raise AssertionError(f"Button not found: {label}")


class LiveTelemetryIdentityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.profile = {
            "hashrate_ths": 200.0,
            "max_watts": 3_500,
            "base_efficiency_j_th": 17.5,
            "hardware_cost_usd": 5_000.0,
            "min_watts": 1_800,
        }
        self.identity = build_telemetry_identity(
            "Antminer S21 (200 TH/s, 3500W)",
            self.profile,
        )

    def test_identity_changes_with_miner_or_hardware_configuration(self) -> None:
        changed_model = build_telemetry_identity(
            "Antminer S19k Pro (120 TH/s, 2760W)",
            self.profile,
        )
        changed_profile = build_telemetry_identity(
            "Antminer S21 (200 TH/s, 3500W)",
            {**self.profile, "max_watts": 3_400},
        )

        self.assertNotEqual(self.identity, changed_model)
        self.assertNotEqual(self.identity, changed_profile)

    def test_miner_switch_invalidates_current_and_historical_telemetry(self) -> None:
        state = {}
        telemetry = build_telemetry(datetime.now())
        store_live_telemetry(state, telemetry, self.identity)

        new_identity = build_telemetry_identity(
            "Antminer S19k Pro (120 TH/s, 2760W)",
            self.profile,
        )
        invalidate_live_telemetry(state, new_identity)

        self.assertNotIn("live_telemetry", state)
        self.assertNotIn("live_telemetry_history", state)
        self.assertNotIn("live_hardware_status", state)

    def test_history_is_timestamped_bounded_and_keeps_current_separate(self) -> None:
        state = {}
        start = datetime.now()
        readings = []
        for index in range(3):
            reading = build_telemetry(
                start + timedelta(seconds=index),
                hashrate_ths=100.0 + index,
            )
            readings.append(reading)
            store_live_telemetry(
                state,
                reading,
                self.identity,
                history_limit=2,
            )

        history = get_live_telemetry_history(state, self.identity)
        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["hashrate_ths"], 101.0)
        self.assertEqual(history[1]["hashrate_ths"], 102.0)
        self.assertEqual(history[1]["timestamp"], start + timedelta(seconds=2))
        self.assertIs(state["live_telemetry"], readings[-1])
        self.assertEqual(state["live_telemetry"].hashrate_ths, 102.0)

    def test_missing_telemetry_is_not_reused(self) -> None:
        state = {"live_telemetry": build_telemetry(datetime.now())}
        invalidate_live_telemetry(state, self.identity)

        self.assertNotIn("live_telemetry", state)
        self.assertEqual(
            get_live_telemetry_history(state, self.identity),
            [],
        )

    def test_clear_live_telemetry_removes_current_and_history(self) -> None:
        state = {}
        store_live_telemetry(
            state,
            build_telemetry(datetime.now()),
            self.identity,
        )
        clear_live_telemetry(state)

        self.assertNotIn("live_telemetry", state)
        self.assertNotIn("live_telemetry_identity", state)
        self.assertNotIn("live_telemetry_history", state)


class HealthStatusTests(unittest.TestCase):
    def test_health_status_uses_existing_engine_thresholds(self) -> None:
        self.assertEqual(
            derive_health_status(84.0, 79.0),
            "Healthy",
        )
        self.assertEqual(
            derive_health_status(engine.THERMAL_KILL_SWITCH_C, 79.0),
            "Thermal Warning",
        )
        self.assertEqual(
            derive_health_status(84.0, 80.1),
            "Circuit Warning",
        )
        self.assertEqual(
            derive_health_status(
                engine.THERMAL_KILL_SWITCH_C,
                80.1,
            ),
            "Thermal & Circuit Warning",
        )

    def test_missing_health_inputs_report_awaiting_telemetry(self) -> None:
        self.assertEqual(
            derive_health_status(None, None),
            "Awaiting telemetry",
        )

    def test_missing_cooling_data_is_not_reported_as_normal(self) -> None:
        status_rows = build_status_rows_html(
            "Simulation",
            False,
            None,
            True,
        )
        self.assertIn("Cooling Awaiting", status_rows)
        self.assertNotIn("Cooling Normal", status_rows)


class LiveTelemetryChartTests(unittest.TestCase):
    def test_live_history_chart_contains_hashrate_and_temperature(self) -> None:
        timestamp = datetime.now()
        history = [
            {
                "timestamp": timestamp,
                "hashrate_ths": 100.0,
                "chip_temp_c": 70.0,
            },
            {
                "timestamp": timestamp + timedelta(seconds=1),
                "hashrate_ths": 101.0,
                "chip_temp_c": 71.0,
            },
        ]

        figure = build_live_telemetry_chart(history)

        self.assertEqual(len(figure.data), 2)
        self.assertEqual(figure.data[0].name, "Hashrate")
        self.assertEqual(figure.data[1].name, "Chip Temperature")


class LiveHardwareAppTests(unittest.TestCase):
    def test_successful_hardware_poll_updates_live_dashboard(self) -> None:
        telemetry = build_telemetry(datetime.now())
        with patch.object(
            engine,
            "get_miner_telemetry",
            return_value=telemetry,
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            at.selectbox[0].select("Live Hardware").run(timeout=30)
            click_button(at, "Poll Live Hardware")

        self.assertEqual(len(at.exception), 0)
        self.assertEqual([item.value for item in at.success], [
            "Live hardware status received",
        ])
        self.assertIn("100.00 TH/s", [item.value for item in at.metric])
        self.assertEqual(
            at.session_state["live_hardware_status"],
            "Online",
        )
        self.assertEqual(
            len(at.session_state["live_telemetry_history"]),
            1,
        )

    def test_failed_hardware_poll_clears_live_data_and_reports_error(self) -> None:
        with patch.object(
            engine,
            "get_miner_telemetry",
            side_effect=engine.HardwareConnectionError("offline"),
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            at.selectbox[0].select("Live Hardware").run(timeout=30)
            click_button(at, "Poll Live Hardware")

        self.assertEqual(len(at.exception), 0)
        self.assertIn("offline", [item.value for item in at.error])
        metric_values = [item.value for item in at.metric]
        self.assertEqual(metric_values[:3], ["N/A", "N/A", "N/A"])
        self.assertNotIn("live_telemetry", at.session_state)
        self.assertNotIn("live_telemetry_history", at.session_state)

    def test_miner_switch_invalidates_live_telemetry(self) -> None:
        telemetry = build_telemetry(datetime.now())
        with patch.object(
            engine,
            "get_miner_telemetry",
            return_value=telemetry,
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            at.selectbox[0].select("Live Hardware").run(timeout=30)
            click_button(at, "Poll Live Hardware")
            at.selectbox[1].select(
                "Antminer S19k Pro (120 TH/s, 2760W)"
            ).run(timeout=30)

        self.assertEqual(len(at.exception), 0)
        metric_values = [item.value for item in at.metric]
        self.assertEqual(metric_values[:3], ["N/A", "N/A", "N/A"])

    def test_live_circuit_load_uses_total_power(self) -> None:
        telemetry = build_telemetry(datetime.now())
        telemetry.compute_power_w = 2_000.0
        telemetry.cooling_power_w = 1_300.0
        telemetry.total_power_w = 3_300.0
        with patch.object(
            engine,
            "get_miner_telemetry",
            return_value=telemetry,
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            at.selectbox[0].select("Live Hardware").run(timeout=30)
            click_button(at, "Poll Live Hardware")

        self.assertEqual(len(at.exception), 0)
        html_values = [item.value for item in at.get("html")]
        self.assertTrue(
            any("Circuit Warning" in value for value in html_values)
        )

    def test_pending_auto_optimizer_preserves_existing_behavior(self) -> None:
        at = AppTest.from_file("app.py").run(timeout=30)
        click_button(at, "Enable Auto-Optimize ->")

        self.assertEqual(len(at.exception), 0)
        self.assertGreater(len(at.metric), 0)

    def test_run_simulation_uses_displayed_market_snapshot(self) -> None:
        snapshot = {
            "bitcoin_price_usd": 51_234.0,
            "difficulty": 1.234e14,
            "source": "test-snapshot",
        }
        captured_market_data = []

        def fake_run_simulation(**kwargs):
            captured_market_data.append(kwargs["market_data"])
            return build_summary()

        with (
            patch(
                "streamlit_autorefresh.st_autorefresh",
                return_value=1,
            ),
            patch.object(
                engine,
                "fetch_market_data",
                return_value=snapshot,
            ),
            patch.object(
                engine,
                "run_simulation",
                side_effect=fake_run_simulation,
            ),
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            click_button(at, "Run Simulation")

        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(captured_market_data), 4)
        for market_data in captured_market_data:
            self.assertEqual(market_data["bitcoin_price_usd"], 51_234.0)
            self.assertEqual(market_data["difficulty"], 1.234e14)
            self.assertEqual(market_data["source"], "test-snapshot")
        self.assertEqual(
            at.session_state["market_data"]["bitcoin_price_usd"],
            51_234.0,
        )
        html_values = [item.value for item in at.get("html")]
        self.assertTrue(
            any("Test-Snapshot" in value for value in html_values)
        )

    def test_optimizer_uses_the_same_market_snapshot(self) -> None:
        snapshot = {
            "bitcoin_price_usd": 52_345.0,
            "difficulty": 1.345e14,
            "source": "optimizer-snapshot",
        }
        optimizer_market_data = []
        simulation_market_data = []
        summary = build_summary()

        def fake_optimize_configuration(**kwargs):
            optimizer_market_data.append(kwargs["market_data"])
            return engine.OptimizationResult(
                wattage_target_pct=100,
                peak_throttle_pct=75,
                summary=summary,
            )

        def fake_run_simulation(**kwargs):
            simulation_market_data.append(kwargs["market_data"])
            return summary

        with (
            patch.object(
                engine,
                "optimize_configuration",
                side_effect=fake_optimize_configuration,
            ),
            patch.object(
                engine,
                "run_simulation",
                side_effect=fake_run_simulation,
            ),
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            at.session_state["market_data"] = snapshot
            at.run(timeout=30)
            click_button(at, "Enable Auto-Optimize ->")

        self.assertEqual(len(at.exception), 0)
        self.assertEqual(len(optimizer_market_data), 1)
        self.assertEqual(len(simulation_market_data), 4)
        for market_data in [
            optimizer_market_data[0],
            *simulation_market_data,
        ]:
            self.assertEqual(market_data["bitcoin_price_usd"], 52_345.0)
            self.assertEqual(market_data["difficulty"], 1.345e14)
            self.assertEqual(market_data["source"], "optimizer-snapshot")

    def test_configuration_change_marks_results_stale_then_new_run_refreshes(self) -> None:
        with patch.object(
            engine,
            "run_simulation",
            return_value=build_summary(),
        ):
            at = AppTest.from_file("app.py").run(timeout=30)
            click_button(at, "Run Simulation")
            first_fingerprint = at.session_state[
                "scenario_results_fingerprint"
            ]

            at.session_state["days"] = 45
            at.run(timeout=30)
            stale_warnings = [item.value for item in at.warning]

            click_button(at, "Run Simulation")
            current_fingerprint = at.session_state[
                "scenario_results_fingerprint"
            ]
            current_warnings = [item.value for item in at.warning]

        self.assertEqual(len(at.exception), 0)
        self.assertNotEqual(first_fingerprint, current_fingerprint)
        self.assertTrue(
            any("older configuration" in warning for warning in stale_warnings)
        )
        self.assertFalse(
            any("older configuration" in warning for warning in current_warnings)
        )


if __name__ == "__main__":
    unittest.main()
