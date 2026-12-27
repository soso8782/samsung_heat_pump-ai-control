import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import nasa_capabilities


class NasaCapabilitiesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = str(Path(self.tmp.name) / "tc.db")
        with sqlite3.connect(self.db) as c:
            c.execute("CREATE TABLE meta(k TEXT PRIMARY KEY, v TEXT)")
            c.execute("CREATE TABLE samples(ts INTEGER, entity TEXT, value REAL)")
            c.execute("INSERT INTO meta VALUES('freshness', ?)", (json.dumps({
                "Prietok vody (NASA)": [1000, 180, True],
                "Príkon vonkajšej jednotky (NASA)": [700, 180, True],
            }),))
            c.executemany("INSERT INTO samples VALUES(?,?,?)", [
                (1000, "Prietok vody (NASA)", 15.5),
                (700, "Príkon vonkajšej jednotky (NASA)", 900),
            ])
        self.cfg = {"TC_DB": self.db}

    def test_existing_nasa_fields_report_fresh_stale_and_missing(self):
        rows = nasa_capabilities.report(self.cfg, now=1100)
        by_key = {row["key"]: row for row in rows}
        self.assertEqual(by_key["prietok"]["status"], "fresh")
        self.assertEqual(by_key["prietok"]["value"], 15.5)
        self.assertEqual(by_key["prikon_jednotky"]["status"], "stale")
        self.assertIsNone(by_key["prikon_jednotky"]["value"])
        self.assertEqual(by_key["frekvencia"]["status"], "missing")
        self.assertIn("tepelny_vykon", by_key)

    def test_profile_zone_sensors_are_included(self):
        profile = {"esp": {"entity": {"flow": "Prietok vody (NASA)"}},
                   "house": {"sensors": {"supply": "sensor.supply"},
                             "zones": [{"room": "living", "sensors": {"temperature": "sensor.living"}},
                                       {"room": "bedroom", "sensors": {"temperature": "sensor.bedroom"}}]}}
        with patch.object(nasa_capabilities.profil, "load", return_value=profile):
            rows = nasa_capabilities.report(self.cfg, now=1100)
        keys = {row["key"] for row in rows}
        self.assertTrue({"profile:flow", "house:supply", "zone:living:temperature", "zone:bedroom:temperature"} <= keys)

    def test_optional_message_entity_uses_local_sample(self):
        with sqlite3.connect(self.db) as c:
            c.execute("INSERT INTO samples VALUES(?,?,?)", (1090, "sensor.custom_flow", 12.0))
        rows = nasa_capabilities.report({**self.cfg, "NASA_OPTIONAL_ENTITIES": {"0x42D8": "sensor.custom_flow"}}, now=1100)
        row = next(row for row in rows if row["key"] == "message:0x42d8")
        self.assertEqual((row["status"], row["value"], row["entity"]), ("fresh", 12.0, "sensor.custom_flow"))

    def test_no_database_returns_missing_candidates(self):
        with patch.object(nasa_capabilities, "tcq", side_effect=sqlite3.OperationalError("missing")):
            rows = nasa_capabilities.report({}, now=1100)
        self.assertTrue(rows)
        self.assertTrue(all(row["status"] in ("missing", "unmapped") for row in rows))
        self.assertEqual(next(row for row in rows if row["key"] == "message:0x42d8")["status"], "unmapped")


if __name__ == "__main__":
    unittest.main()
