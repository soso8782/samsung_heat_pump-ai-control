import contextlib
import io
import json
import unittest

import simulate_floor


class SimulateFloorTest(unittest.TestCase):
    def test_zero_argument_cli_remains_json_report(self):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            simulate_floor.main([])
        report = json.loads(output.getvalue())
        self.assertEqual(report["system_type"], "mixed")
        self.assertEqual(report["simulation"]["scenario"], "baseline")
        self.assertEqual(report["learning"]["window_hours"], 48)

    def test_all_emitters_have_expected_order_of_response(self):
        reports = {e: simulate_floor.simulate(e) for e in ("radiator", "mixed", "floor")}
        readings = [reports[e]["simulation"]["room_temperature_c_at_hours"]["6"] for e in ("radiator", "mixed", "floor")]
        self.assertEqual([r["system_type"] for r in reports.values()], ["radiator", "mixed", "floor"])
        # Starting below target, the shorter response time warms the zone more.
        self.assertGreater(readings[0], readings[1])
        self.assertGreater(readings[1], readings[2])

    def test_missing_sensor_is_reported_without_fresh_fallback(self):
        report = simulate_floor.simulate("floor", "missing_sensor")
        self.assertIsNone(report["zones"][0]["temperature_c"])
        self.assertEqual(report["zones"][0]["status"], "no_temperature")
        self.assertIsNone(report["simulation"]["room_temperature_c_at_hours"]["48"])

    def test_manual_override_and_morning_recovery_change_trace(self):
        baseline = simulate_floor.simulate("mixed", "baseline")["simulation"]["room_temperature_c_at_hours"]
        override = simulate_floor.simulate("mixed", "manual_override")["simulation"]["room_temperature_c_at_hours"]
        recovery = simulate_floor.simulate("mixed", "morning_recovery")["simulation"]["room_temperature_c_at_hours"]
        self.assertGreater(override["24"], baseline["24"])
        self.assertLess(recovery["6"], baseline["6"])
        self.assertGreater(recovery["18"], recovery["6"])

    def test_invalid_emitter_rejected(self):
        with self.assertRaises(ValueError):
            simulate_floor.simulate("boiler")


if __name__ == "__main__":
    unittest.main()
