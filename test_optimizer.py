"""Offline tests for the advisory optimizer."""

import unittest

from optimizer import simulate


class OptimizerTests(unittest.TestCase):
    def test_returns_twenty_four_json_friendly_hours(self):
        history = [
            {"ts": 1_800_000_000 + i * 3600, "room": 20 + i * 0.04,
             "outdoor": 4, "kw": 0.8 if i % 2 else 0.4, "cop": 3.1}
            for i in range(30)
        ]
        result = simulate(history, [{"outdoor": 3, "cop": 3, "price": 0.2}])
        self.assertEqual(len(result["hours"]), 24)
        self.assertEqual(set(result), {"hours", "mae", "validation", "cost", "baseline_cost", "status"})
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["validation"])
        self.assertTrue(all(set(h) == {"room", "kw", "cost"} for h in result["hours"]))

    def test_missing_power_and_timestamp_gaps_are_excluded(self):
        history = [
            {"ts": i * 3600, "room": 20 + i * 0.1, "outdoor": 5, "kw": 0.5, "cop": 3}
            for i in range(10)
        ]
        history[5]["kw"] = None
        history[7]["ts"] += 7200
        result = simulate(history, [], target=21)
        self.assertTrue(all(h["kw"] >= 0 for h in result["hours"]))
        self.assertEqual(len(result["hours"]), 24)

    def test_full_grid_cost(self):
        plan = simulate([{"room": 19, "outdoor": -5, "kw": 1.5}],
                        [{"outdoor": -5, "price": 0.15 + i/100} for i in range(24)])
        self.assertGreater(plan["cost"], 0)
        self.assertGreater(plan["baseline_cost"], 0)
        for i, hour in enumerate(plan["hours"]):
            self.assertAlmostEqual(hour["cost"], hour["kw"] * (0.15 + i/100), places=4)

    def test_empty_inputs_produce_safe_default_plan(self):
        result = simulate([], [])
        self.assertEqual(len(result["hours"]), 24)
        self.assertEqual(result["mae"], 0.0)
        self.assertEqual(result["validation"], [])


if __name__ == "__main__":
    unittest.main()
