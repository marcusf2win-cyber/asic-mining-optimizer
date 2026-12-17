"""Quick verification tests for the High-Density Compute Thermal & Power Optimizer."""

import unittest
from datetime import datetime
from unittest.mock import patch

import requests

import engine


class EngineVerificationTests(unittest.TestCase):
    def test_fallback_api_returns_safe_defaults(self) -> None:
        with patch.object(
            engine.requests,
            "get",
            side_effect=requests.ConnectionError("offline"),
        ):
            market = engine.fetch_market_data()

        self.assertEqual(market["source"], "fallback")
        self.assertEqual(
            market["bitcoin_price_usd"],
            engine.FALLBACK_BTC_PRICE_USD,
        )
        self.assertEqual(market["difficulty"], engine.FALLBACK_DIFFICULTY)

    def test_tou_peak_throttling(self) -> None:
        self.assertEqual(
            engine.apply_tou_power_limit(3_500, 16),
            engine.PEAK_POWER_LIMIT_W,
        )
        self.assertEqual(
            engine.apply_tou_power_limit(3_500, 15),
            3_500,
        )
        self.assertEqual(
            engine.get_electricity_rate(16),
            engine.PEAK_RATE,
        )

    def test_custom_peak_throttle_limit(self) -> None:
        self.assertEqual(
            engine.apply_tou_power_limit(3_500, 16, 1_750),
            1_750,
        )

    def test_open_meteo_fallback_returns_hourly_defaults(self) -> None:
        with patch.object(
            engine.requests,
            "get",
            side_effect=requests.ConnectionError("offline"),
        ):
            weather = engine.fetch_open_meteo_forecast()

        self.assertEqual(weather["source"], "fallback")
        self.assertEqual(len(weather["temperatures_c"]), 24)

    def test_peak_power_is_limited_at_start_of_peak(self) -> None:
        market = {
            "bitcoin_price_usd": 50_000.0,
            "difficulty": 1e14,
            "source": "test",
        }
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            market_data=market,
            is_stock_baseline=True,
        )
        peak_start = engine.PEAK_START_HOUR * 60 // engine.INTERVAL_MINUTES
        self.assertEqual(
            summary.history[peak_start].telemetry.compute_power_w,
            engine.PEAK_POWER_LIMIT_W,
        )

    def test_optimizer_finds_safe_grid_winner(self) -> None:
        market = {
            "bitcoin_price_usd": 50_000.0,
            "difficulty": 1e14,
            "source": "test",
        }
        result = engine.optimize_configuration(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            market_data=market,
        )

        self.assertIn(result.wattage_target_pct, range(50, 101, 5))
        self.assertIn(result.peak_throttle_pct, (50, 75, 100))
        self.assertLessEqual(
            result.summary.peak_chip_temp_c,
            engine.THERMAL_KILL_SWITCH_C,
        )

    def test_85c_thermal_kill_switch(self) -> None:
        engine.reset_safety_state()
        model = "Antminer S21 (200 TH/s, 3500W)"
        history = []

        for interval_idx in range(5):
            telemetry = engine.MinerTelemetry(
                timestamp=datetime.now(),
                hashrate_ths=200.0,
                chip_temp_c=86.0,
                ambient_temp_c=38.0,
                compute_power_w=3_500,
                cooling_power_w=210.0,
                total_power_w=3_710.0,
                efficiency_j_th=17.5,
                interval_idx=interval_idx,
            )
            history.append(
                engine.IntervalResult(
                    telemetry=telemetry,
                    bitcoin_price_usd=50_000.0,
                    difficulty=1e14,
                    hashprice_usd_per_th_day=0.1,
                    electricity_rate=0.32,
                    revenue_usd=0.0,
                    electricity_cost_usd=0.0,
                    net_profit_usd=0.0,
                    cumulative_profit_usd=0.0,
                    power_target_w=3_500,
                    tuning_action="hold",
                )
            )

        next_power, action = engine.auto_tune_step(
            5,
            history,
            3_500,
            model,
        )
        self.assertEqual(next_power, 0)
        self.assertEqual(action, "thermal_kill")

    def test_custom_hardware_profile(self) -> None:
        profile = engine.build_custom_hardware_profile(
            hashrate_ths=50.0,
            max_watts=1_000,
            purchase_price_usd=1_200.0,
        )
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model=engine.CUSTOM_HARDWARE_LABEL,
            market_data={
                "bitcoin_price_usd": 50_000.0,
                "difficulty": 1e14,
                "source": "test",
            },
            hardware_profile=profile,
        )

        self.assertEqual(summary.miner_model, engine.CUSTOM_HARDWARE_LABEL)
        self.assertGreater(summary.avg_hashrate_ths, 0)
        self.assertEqual(profile["base_efficiency_j_th"], 20.0)

    def test_solar_ramps_power_during_sun_hours(self) -> None:
        engine.reset_safety_state()
        history = []
        for interval_idx in range(5):
            telemetry = engine.MinerTelemetry(
                timestamp=datetime.now(),
                hashrate_ths=200.0,
                chip_temp_c=60.0,
                ambient_temp_c=30.0,
                compute_power_w=1_800,
                cooling_power_w=108.0,
                total_power_w=1_908.0,
                efficiency_j_th=18.0,
                interval_idx=interval_idx,
            )
            history.append(
                engine.IntervalResult(
                    telemetry=telemetry,
                    bitcoin_price_usd=50_000.0,
                    difficulty=1e14,
                    hashprice_usd_per_th_day=0.1,
                    electricity_rate=0.32,
                    revenue_usd=0.0,
                    electricity_cost_usd=0.0,
                    net_profit_usd=0.0,
                    cumulative_profit_usd=0.0,
                    power_target_w=1_800,
                    tuning_action="hold",
                )
            )

        next_power, action = engine.auto_tune_step(
            interval_idx=5,
            history=history,
            current_power=1_800,
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            solar_generation_kw=5.0,
            hour=12.0,
        )
        self.assertEqual(next_power, 2_000)
        self.assertEqual(action, "solar")

    def test_solar_ramp_repeats_in_simulation(self) -> None:
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            initial_power=1_800,
            market_data={
                "bitcoin_price_usd": 50_000.0,
                "difficulty": 1e14,
                "source": "test",
            },
            solar_generation_kw=5.0,
        )
        solar_actions = [
            item
            for item in summary.history
            if item.tuning_action == "solar"
        ]
        self.assertGreaterEqual(len(solar_actions), 2)

    def test_solar_generation_offsets_grid_power(self) -> None:
        _, electricity_cost, _ = engine.calculate_profitability(
            hashrate_ths=100.0,
            total_power_w=3_500.0,
            hashprice_usd_per_th_day=0.1,
            electricity_rate=0.48,
            interval_hours=1.0,
            solar_generation_kw=5.0,
        )
        self.assertEqual(electricity_cost, 0.0)

    def test_circuit_safety_limits(self) -> None:
        self.assertIsNone(
            engine.get_circuit_safety_warning(1_440, "120V 15A")
        )
        self.assertIn(
            "1,500W",
            engine.get_circuit_safety_warning(1_500, "120V 15A"),
        )
        self.assertEqual(
            engine.get_circuit_continuous_limit("240V 20A"),
            3_840,
        )

    def test_hardware_exports_are_syntactically_valid(self) -> None:
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            market_data={
                "bitcoin_price_usd": 50_000.0,
                "difficulty": 1e14,
                "source": "test",
            },
        )
        toml_export = engine.build_braiins_os_toml(summary)
        python_export = engine.build_live_controller_script(summary)

        self.assertIn("[pool]", toml_export)
        self.assertIn("[tuner]", toml_export)
        compile(python_export, "live_controller.py", "exec")

    def test_winter_heating_credit_is_added_to_effective_profit(self) -> None:
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            market_data={
                "bitcoin_price_usd": 50_000.0,
                "difficulty": 1e14,
                "source": "test",
            },
            winter_heating_credit=True,
        )
        if datetime.now().month in engine.WINTER_MONTHS:
            self.assertGreater(summary.winter_heat_credit_usd, 0)
            self.assertGreater(
                summary.effective_net_profit_usd,
                summary.total_net_profit_usd,
            )
        else:
            self.assertEqual(summary.winter_heat_credit_usd, 0)

    def test_hosting_comparison_uses_12_month_projection(self) -> None:
        summary = engine.run_simulation(
            days=7,
            cooling_type="Air Ducting",
            miner_model="Antminer S21 (200 TH/s, 3500W)",
            market_data={
                "bitcoin_price_usd": 50_000.0,
                "difficulty": 1e14,
                "source": "test",
            },
        )
        comparison = engine.calculate_hosting_comparison(summary)
        self.assertEqual(comparison.hosting_uptime, 0.98)
        self.assertEqual(comparison.hosting_rate_usd_per_kwh, 0.075)
        self.assertEqual(comparison.home_cooling_cost_usd, 0.0)
        self.assertAlmostEqual(
            comparison.home_annual_net_usd,
            summary.effective_net_profit_usd / summary.total_days * 365,
        )
        self.assertEqual(comparison.hosted_daily_net_usd, comparison.hosted_annual_net_usd / 365)

    def test_live_hardware_placeholder_returns_clean_error(self) -> None:
        with self.assertRaises(engine.HardwareConnectionError):
            engine.get_miner_telemetry(
                power_target_w=0,
                ambient_temp_c=0.0,
                cooling_type="Air Ducting",
                interval_idx=0,
                miner_model="Antminer S21 (200 TH/s, 3500W)",
                live_hardware=True,
            )


if __name__ == "__main__":
    unittest.main()
