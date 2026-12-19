"""Direct sidebar rendering regression tests."""

from __future__ import annotations

import unittest

from streamlit.testing.v1 import AppTest


def sidebar_controls_script() -> None:
    from dataclasses import asdict

    import streamlit as st

    from ui.sidebar import render_sidebar
    from ui.state import initialize_application_state

    initialize_application_state(
        {
            "utility_rates": {"off_peak": 0.32, "peak": 0.48},
            "circuit_breaker": "240V 20A",
            "favorite_miner": "Antminer S21 (200 TH/s, 3500W)",
        }
    )
    st.session_state["sidebar_controls"] = asdict(render_sidebar())


class SidebarRenderingTests(unittest.TestCase):
    def run_sidebar(self) -> AppTest:
        at = AppTest.from_function(sidebar_controls_script).run(timeout=30)
        self.assertEqual(len(at.exception), 0)
        return at

    def test_sidebar_controls_are_constructed_with_defaults(self) -> None:
        at = self.run_sidebar()

        controls = at.session_state["sidebar_controls"]
        self.assertEqual(controls["selected_page"], "Dashboard")
        self.assertEqual(controls["app_mode"], "Simulation")
        self.assertEqual(
            controls["miner_model"],
            "Antminer S21 (200 TH/s, 3500W)",
        )
        self.assertIsNone(controls["custom_profile"])
        self.assertEqual(controls["days"], 30)
        self.assertFalse(controls["run_clicked"])
        self.assertFalse(controls["poll_clicked"])

    def test_navigation_selection_is_returned_by_sidebar_controls(self) -> None:
        at = self.run_sidebar()
        at.session_state["primary_navigation"] = "Analytics"
        at.run(timeout=30)

        self.assertEqual(
            at.session_state["sidebar_controls"]["selected_page"],
            "Analytics",
        )

    def test_custom_hardware_values_construct_a_custom_profile(self) -> None:
        at = self.run_sidebar()
        at.session_state["miner_model"] = "Custom Hardware"
        at.session_state["custom_hashrate"] = 50.0
        at.session_state["custom_max_watts"] = 1_000
        at.session_state["custom_purchase_price"] = 1_200
        at.run(timeout=30)

        controls = at.session_state["sidebar_controls"]
        self.assertEqual(controls["miner_model"], "Custom Hardware")
        self.assertEqual(controls["custom_profile"]["hashrate_ths"], 50.0)
        self.assertEqual(controls["custom_profile"]["max_watts"], 1_000)
        self.assertEqual(
            controls["custom_profile"]["base_efficiency_j_th"],
            20.0,
        )
        self.assertEqual(
            controls["custom_profile"]["hardware_cost_usd"],
            1_200.0,
        )

    def test_pending_auto_optimizer_action_is_set_and_rerun(self) -> None:
        at = self.run_sidebar()
        button = next(
            button
            for button in at.button
            if button.label == "Enable Auto-Optimize ->"
        )
        button.click().run(timeout=30)

        self.assertEqual(len(at.exception), 0)
        self.assertTrue(at.session_state["pending_auto_optimizer"])


if __name__ == "__main__":
    unittest.main()
