import unittest
from datetime import datetime, timezone

from orchestrator.demo_data import METRIC_DEFINITIONS, api_response, build_demo_data
from orchestrator.simulation import DemoSimulation


class DemoDataTests(unittest.TestCase):
    def test_build_demo_data_has_24_points_per_metric_and_is_synthetic(self):
        now = datetime(2026, 12, 4, 8, 0, tzinfo=timezone.utc)
        payload = build_demo_data(now)
        self.assertEqual(payload["source"], "synthetic demonstration data")
        self.assertEqual(payload["generated_at"], now.isoformat())
        self.assertEqual(len(payload["metrics"]), len(METRIC_DEFINITIONS))
        self.assertIn("SIMULATION ONLY", payload["safety_notice"])
        for metric in payload["metrics"]:
            self.assertEqual(len(metric["series"]), 24)
            self.assertIsInstance(metric["current"], (int, float))

    def test_overview_explains_that_derived_values_are_not_safety_limits(self):
        _, payload = api_response("/api/overview", datetime(2026, 12, 4, tzinfo=timezone.utc))
        self.assertIn("not a storage balance", payload["observations"][0]["detail"])
        self.assertIn("No site-specific", payload["observations"][1]["detail"])

    def test_api_routes_are_explicit(self):
        status, payload = api_response("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["mode"], "synthetic-simulation")
        status, payload = api_response("/api/unknown")
        self.assertEqual(status, 404)
        self.assertIn("error", payload)


class SimulationTests(unittest.TestCase):
    def test_control_request_changes_demo_state_but_never_sends_command(self):
        simulation = DemoSimulation()
        event = simulation.simulate_request({"channel": "gate_position_pct", "value": 44})
        snapshot = simulation.snapshot()
        self.assertEqual(snapshot["controls"]["gate_position_pct"], 44.0)
        self.assertFalse(event["command_sent"])
        self.assertIn("NOT TRANSMITTED", event["result"])
        self.assertEqual(len(snapshot["events"]), 1)

    def test_simulation_rejects_unknown_channels_and_invalid_values(self):
        simulation = DemoSimulation()
        for payload in (
            {"channel": "plc_write", "value": 1},
            {"channel": "gate_position_pct", "value": 101},
            {"channel": "gate_position_pct", "value": True},
            {"channel": "gate_position_pct", "value": float("nan")},
            {"channel": "gate_position_pct", "value": 10**1000},
        ):
            with self.subTest(payload=payload), self.assertRaises(ValueError):
                simulation.simulate_request(payload)


if __name__ == "__main__":
    unittest.main()
