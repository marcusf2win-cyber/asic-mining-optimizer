"""Direct regression tests for session-state and query-parameter helpers."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import ui.state as state


PROFILE_DEFAULTS = {
    "utility_rates": {"off_peak": 0.31, "peak": 0.47},
    "circuit_breaker": "120V 15A",
    "favorite_miner": "Bitaxe Supra Home Unit (0.7 TH/s, 15W)",
}


class StateDefaultsTests(unittest.TestCase):
    def test_initialize_application_state_sets_expected_defaults(self) -> None:
        session_state = {}
        query_params = {}
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "query_params", query_params),
        ):
            state.initialize_application_state(PROFILE_DEFAULTS)

        self.assertEqual(session_state["off_peak_rate"], 0.31)
        self.assertEqual(session_state["peak_rate"], 0.47)
        self.assertEqual(session_state["circuit_breaker"], "120V 15A")
        self.assertEqual(
            session_state["miner_model"],
            "Bitaxe Supra Home Unit (0.7 TH/s, 15W)",
        )
        self.assertEqual(session_state["app_mode"], "Simulation")
        self.assertEqual(session_state["custom_hashrate"], 100.0)
        self.assertEqual(session_state["custom_max_watts"], 3_500)
        self.assertEqual(session_state["custom_purchase_price"], 5_000)
        self.assertEqual(session_state["solar_generation_kw"], 0.0)
        self.assertEqual(session_state["hosting_rate"], 0.075)
        self.assertEqual(session_state["cooling_mode"], "Air Ducting")
        self.assertEqual(session_state["days"], 30)
        self.assertFalse(session_state["stress_test"])
        self.assertFalse(session_state["winter_heating_credit"])
        self.assertEqual(session_state["wattage_target_pct"], 100)
        self.assertEqual(session_state["peak_throttle_pct"], 75)
        self.assertTrue(session_state["query_params_initialized"])

    def test_existing_session_values_are_preserved(self) -> None:
        session_state = {
            "off_peak_rate": 0.29,
            "miner_model": "Custom Hardware",
            "days": 45,
        }
        query_params = {}
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "query_params", query_params),
        ):
            state.initialize_application_state(PROFILE_DEFAULTS)

        self.assertEqual(session_state["off_peak_rate"], 0.29)
        self.assertEqual(session_state["miner_model"], "Custom Hardware")
        self.assertEqual(session_state["days"], 45)


class ProfileFallbackTests(unittest.TestCase):
    def test_invalid_json_returns_safe_personal_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            path.write_text("{", encoding="utf-8")
            with (
                patch.object(state, "PROFILES_PATH", path),
                patch.object(state.st, "error") as error,
            ):
                profile = state.load_profile_defaults()

        self.assertEqual(
            profile["utility_rates"],
            {"off_peak": 0.32, "peak": 0.48},
        )
        self.assertEqual(profile["circuit_breaker"], "240V 20A")
        self.assertEqual(
            profile["favorite_miner"],
            "Antminer S21 (200 TH/s, 3500W)",
        )
        error.assert_called_once()

    def test_missing_required_profile_values_return_safe_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profiles.json"
            path.write_text(
                json.dumps({"utility_rates": {"off_peak": 0.31}}),
                encoding="utf-8",
            )
            with (
                patch.object(state, "PROFILES_PATH", path),
                patch.object(state.st, "error") as error,
            ):
                profile = state.load_profile_defaults()

        self.assertEqual(
            profile["utility_rates"],
            {"off_peak": 0.32, "peak": 0.48},
        )
        error.assert_called_once()


class QueryParameterTests(unittest.TestCase):
    def test_parse_query_param_converts_supported_types(self) -> None:
        self.assertEqual(state.parse_query_param("app_mode", "Simulation"), "Simulation")
        self.assertEqual(state.parse_query_param("custom_hashrate", "50.5"), 50.5)
        self.assertEqual(state.parse_query_param("custom_max_watts", "3500"), 3500)
        self.assertTrue(state.parse_query_param("stress_test", ["true"]))
        self.assertFalse(state.parse_query_param("winter_heating_credit", "false"))

    def test_invalid_boolean_query_value_raises_value_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be true or false"):
            state.parse_query_param("stress_test", "yes")

    def test_invalid_numeric_query_value_raises_value_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "could not convert string to float"):
            state.parse_query_param("custom_hashrate", "not-a-number")

    def test_initialize_query_params_applies_valid_values_and_reports_invalid(self) -> None:
        session_state = {}
        query_params = {
            "app_mode": "Simulation",
            "custom_max_watts": "4200",
            "stress_test": "true",
            "peak_rate": "not-a-number",
        }
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "query_params", query_params),
            patch.object(state.st, "error") as error,
        ):
            state.initialize_query_params()

        self.assertEqual(session_state["app_mode"], "Simulation")
        self.assertEqual(session_state["custom_max_watts"], 4200)
        self.assertTrue(session_state["stress_test"])
        self.assertNotIn("peak_rate", session_state)
        self.assertTrue(session_state["query_params_initialized"])
        error.assert_called_once()

    def test_initialize_query_params_runs_only_once(self) -> None:
        session_state = {"query_params_initialized": True}
        query_params = {"days": "45"}
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "query_params", query_params),
        ):
            state.initialize_query_params()

        self.assertNotIn("days", session_state)

    def test_sync_query_params_serializes_supported_values(self) -> None:
        session_state = {
            "app_mode": "Simulation",
            "custom_hashrate": 50.5,
            "custom_max_watts": 4200,
            "stress_test": True,
            "winter_heating_credit": False,
        }
        query_params = {}
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "query_params", query_params),
        ):
            state.sync_query_params()

        self.assertEqual(query_params["app_mode"], "Simulation")
        self.assertEqual(query_params["custom_hashrate"], "50.5")
        self.assertEqual(query_params["custom_max_watts"], "4200")
        self.assertEqual(query_params["stress_test"], "true")
        self.assertEqual(query_params["winter_heating_credit"], "false")


class SimulationFreshnessTests(unittest.TestCase):
    def setUp(self) -> None:
        self.session_state = {
            "miner_model": "Antminer S21 (200 TH/s, 3500W)",
            "cooling_mode": "Air Ducting",
            "off_peak_rate": 0.32,
            "peak_rate": 0.48,
            "days": 30,
            "stress_test": False,
            "solar_generation_kw": 0.0,
            "winter_heating_credit": False,
            "wattage_target_pct": 100,
            "peak_throttle_pct": 75,
            "app_mode": "Simulation",
            "circuit_breaker": "240V 20A",
            "hosting_rate": 0.075,
            "selected_page": "Dashboard",
        }
        self.ambient_temperatures = [30.0] * 24
        self.market_data = {
            "bitcoin_price_usd": 50_000.0,
            "difficulty": 1e14,
            "source": "test",
        }

    def build_fingerprint(self) -> str:
        fingerprint = state.build_simulation_fingerprint(
            self.session_state,
            self.ambient_temperatures,
            self.market_data,
        )
        self.assertIsNotNone(fingerprint)
        return fingerprint

    def test_relevant_configuration_change_makes_results_stale(self) -> None:
        fingerprint = self.build_fingerprint()
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }
        self.session_state["scenario_results_fingerprint"] = fingerprint

        self.session_state["days"] = 45
        changed_fingerprint = self.build_fingerprint()
        results, stale = state.get_scenario_results_status(
            self.session_state,
            changed_fingerprint,
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertTrue(stale)

    def test_every_material_input_changes_the_fingerprint(self) -> None:
        original = self.build_fingerprint()
        for key in state.SIMULATION_INPUT_KEYS:
            with self.subTest(key=key):
                changed = dict(self.session_state)
                value = changed[key]
                if isinstance(value, bool):
                    changed[key] = not value
                elif isinstance(value, int):
                    changed[key] = value + 1
                elif isinstance(value, float):
                    changed[key] = value + 0.01
                else:
                    changed[key] = f"{value} changed"
                fingerprint = state.build_simulation_fingerprint(
                    changed,
                    self.ambient_temperatures,
                    self.market_data,
                )
                self.assertNotEqual(fingerprint, original)

    def test_market_and_weather_changes_change_the_fingerprint(self) -> None:
        original = self.build_fingerprint()
        changed_market = {
            **self.market_data,
            "bitcoin_price_usd": 51_000.0,
        }
        changed_weather = [31.0] * 24

        market_fingerprint = state.build_simulation_fingerprint(
            self.session_state,
            self.ambient_temperatures,
            changed_market,
        )
        weather_fingerprint = state.build_simulation_fingerprint(
            self.session_state,
            changed_weather,
            self.market_data,
        )

        self.assertNotEqual(market_fingerprint, original)
        self.assertNotEqual(weather_fingerprint, original)

    def test_unrelated_ui_changes_do_not_invalidate_results(self) -> None:
        fingerprint = self.build_fingerprint()
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }
        self.session_state["scenario_results_fingerprint"] = fingerprint

        self.session_state["app_mode"] = "Live Hardware"
        self.session_state["selected_page"] = "Analytics"
        self.session_state["circuit_breaker"] = "120V 15A"
        self.session_state["hosting_rate"] = 0.10
        unchanged_fingerprint = self.build_fingerprint()
        _, stale = state.get_scenario_results_status(
            self.session_state,
            unchanged_fingerprint,
        )

        self.assertFalse(stale)

    def test_new_simulation_restores_current_status(self) -> None:
        old_fingerprint = self.build_fingerprint()
        results = {"auto": object()}
        self.session_state["scenario_results"] = results
        self.session_state["scenario_results_fingerprint"] = old_fingerprint

        self.session_state["days"] = 45
        new_fingerprint = self.build_fingerprint()
        state.store_scenario_results(
            self.session_state,
            results,
            new_fingerprint,
        )
        _, stale = state.get_scenario_results_status(
            self.session_state,
            new_fingerprint,
        )

        self.assertFalse(stale)

    def test_partial_state_returns_no_fingerprint(self) -> None:
        del self.session_state["days"]

        fingerprint = state.build_simulation_fingerprint(
            self.session_state,
            self.ambient_temperatures,
            self.market_data,
        )

        self.assertIsNone(fingerprint)

    def test_partial_results_are_not_treated_as_completed(self) -> None:
        self.session_state["scenario_results"] = {"auto": object()}
        self.session_state["scenario_results_fingerprint"] = (
            self.build_fingerprint()
        )

        results, stale = state.get_scenario_results_status(
            self.session_state,
            self.build_fingerprint(),
        )

        self.assertIsNone(results)
        self.assertFalse(stale)

    def test_both_fingerprints_missing_marks_results_stale(self) -> None:
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }

        results, stale = state.get_scenario_results_status(
            self.session_state,
            None,
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertTrue(stale)

    def test_current_fingerprint_missing_marks_results_stale(self) -> None:
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }
        self.session_state["scenario_results_fingerprint"] = "stored"

        results, stale = state.get_scenario_results_status(
            self.session_state,
            None,
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertTrue(stale)

    def test_stored_fingerprint_missing_marks_results_stale(self) -> None:
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }

        results, stale = state.get_scenario_results_status(
            self.session_state,
            "current",
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertTrue(stale)

    def test_equal_valid_fingerprints_keep_results_current(self) -> None:
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }
        self.session_state["scenario_results_fingerprint"] = "current"

        results, stale = state.get_scenario_results_status(
            self.session_state,
            "current",
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertFalse(stale)

    def test_different_valid_fingerprints_mark_results_stale(self) -> None:
        self.session_state["scenario_results"] = {
            "stock": object(),
            "auto": object(),
            "air": object(),
            "liquid": object(),
            "market": self.market_data,
        }
        self.session_state["scenario_results_fingerprint"] = "stored"

        results, stale = state.get_scenario_results_status(
            self.session_state,
            "current",
        )

        self.assertIs(results, self.session_state["scenario_results"])
        self.assertTrue(stale)


class MarketDataNormalizationTests(unittest.TestCase):
    def test_normalize_market_data_returns_one_consistent_snapshot(self) -> None:
        market_data = state.normalize_market_data(
            {
                "bitcoin_price_usd": "50000",
                "difficulty": "100000000000000",
                "source": "test",
                "error": "ignored",
            }
        )

        self.assertEqual(market_data["bitcoin_price_usd"], 50_000.0)
        self.assertEqual(market_data["difficulty"], 1e14)
        self.assertEqual(market_data["source"], "test")
        self.assertNotIn("error", market_data)

    def test_missing_market_data_raises_explicit_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "Market data is unavailable"):
            state.normalize_market_data(None)

    def test_partial_market_data_raises_explicit_error(self) -> None:
        with self.assertRaisesRegex(ValueError, "bitcoin_price_usd"):
            state.normalize_market_data(
                {
                    "bitcoin_price_usd": 50_000.0,
                    "source": "test",
                }
            )

    def test_non_finite_market_data_raises_explicit_error(self) -> None:
        for bitcoin_price, difficulty in (
            (float("nan"), 1e14),
            (float("inf"), 1e14),
            (50_000.0, float("nan")),
            (50_000.0, float("inf")),
        ):
            with self.subTest(
                bitcoin_price=bitcoin_price,
                difficulty=difficulty,
            ):
                with self.assertRaisesRegex(ValueError, "finite"):
                    state.normalize_market_data(
                        {
                            "bitcoin_price_usd": bitcoin_price,
                            "difficulty": difficulty,
                            "source": "test",
                        }
                    )

    def test_zero_and_negative_market_values_are_rejected(self) -> None:
        for bitcoin_price, difficulty in (
            (0.0, 1e14),
            (-1.0, 1e14),
            (50_000.0, 0.0),
            (50_000.0, -1.0),
        ):
            with self.subTest(
                bitcoin_price=bitcoin_price,
                difficulty=difficulty,
            ):
                with self.assertRaisesRegex(ValueError, "greater than zero"):
                    state.normalize_market_data(
                        {
                            "bitcoin_price_usd": bitcoin_price,
                            "difficulty": difficulty,
                            "source": "test",
                        }
                    )


class PresetTests(unittest.TestCase):
    def test_apply_preset_updates_session_state_and_reruns(self) -> None:
        session_state = {"days": 90, "stress_test": True}
        with (
            patch.object(state.st, "session_state", session_state),
            patch.object(state.st, "rerun") as rerun,
        ):
            state.apply_preset("Fresno Summer Peak")

        self.assertEqual(session_state["app_mode"], "Simulation")
        self.assertEqual(session_state["days"], 30)
        self.assertTrue(session_state["stress_test"])
        self.assertEqual(session_state["circuit_breaker"], "240V 20A")
        rerun.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
