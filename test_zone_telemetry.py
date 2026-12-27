import unittest
from unittest.mock import patch

import zone_telemetry


class ZoneTelemetryTests(unittest.TestCase):
    def test_optional_telemetry_is_empty_without_mapping(self):
        with patch.object(zone_telemetry.nasa_capabilities, "report", side_effect=AssertionError("unexpected report")):
            self.assertEqual(zone_telemetry.build_zone_telemetry({}), [])
            self.assertEqual(zone_telemetry.build_zone_telemetry({"NASA_OPTIONAL_ENTITIES": "not-json"}), [])

    def test_only_mapped_optional_nasa_rows_exported(self):
        rows = [
            {"group": "nasa_message", "configured": True, "key": "message:0x42d8",
             "label": "NASA message 0x42D8", "entity": "sensor.zone_a", "status": "fresh", "age_s": 3, "value": 20.25},
            {"group": "nasa_message", "configured": True, "key": "message:0x42d9",
             "label": "NASA message 0x42D9", "entity": "sensor.zone_b", "status": "stale", "age_s": 500, "value": None},
            {"group": "nasa_message", "configured": False, "key": "message:0x42d7",
             "label": "NASA message 0x42D7", "entity": None, "status": "unmapped", "age_s": None, "value": None},
            {"group": "nasa", "configured": True, "key": "water", "entity": "Water", "status": "fresh", "age_s": 2, "value": 32},
        ]
        with patch.object(zone_telemetry.nasa_capabilities, "report", return_value=rows):
            result = zone_telemetry.build_zone_telemetry({"NASA_OPTIONAL_ENTITIES": {"0x42D8": "sensor.zone_a", "0x42D9": "sensor.zone_b"}})
        self.assertEqual([r["key"] for r in result], ["message:0x42d8", "message:0x42d9"])
        self.assertEqual(result[0]["value"], 20.25)
        self.assertEqual(result[0]["unit"], "°C")
        self.assertIsNone(result[1]["value"])
        self.assertEqual(result[1]["status"], "stale")


if __name__ == "__main__":
    unittest.main()
