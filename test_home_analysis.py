import json
import unittest
from unittest.mock import patch
from pathlib import Path
import ha_api
import home_analysis
import floor
import profil


class HomeAnalysis(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(Path(__file__).with_name("example-house.json").read_text())

    def test_inventory(self):
        with patch("room_feed.post", return_value=["sensor.a", "sensor.a", "person.name", "switch.b"]):
            self.assertEqual(home_analysis.sensors({})["entities"], ["sensor.a", "switch.b"])
        self.assertFalse(home_analysis.sensors({})["ok"])

    def test_profile_zone_and_units(self):
        p, errors = profil.validate(self.p, "en")
        self.assertEqual(errors, [])
        p["house"]["max_supply_c"] = 35
        states = {"sensor.manifold_supply": {"state": "104", "attributes": {"unit_of_measurement": "°F"}},
                  "sensor.living_floor": {"state": "24.2"}}
        result = floor.report({}, None, 1000, p, states)
        self.assertEqual(result["water_supply_c"], 40)
        self.assertEqual(result["zones"][0]["floor_c"], 24.2)
        self.assertIn("35", " ".join(result["advice"]["en"]))

    def test_summary_has_no_entity_ids(self):
        self.p["house"]["zones"][0]["emitter"] = "both"
        result = ha_api.home_summary(self.p, {"mode": "advise"})
        self.assertEqual(result, dict(heating_type="underfloor", zone_count=4, floor_zone_count=4,
                                      radiator_zone_count=1, night_schedule="advise"))


if __name__ == "__main__":
    unittest.main()
