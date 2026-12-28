import datetime as dt
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from zoneinfo import ZoneInfo

import restore_audit


class RestoreAuditTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "agent.db"
        self.con = sqlite3.connect(self.path)
        self.addCleanup(self.con.close)
        self.con.execute("CREATE TABLE state(k TEXT PRIMARY KEY, v TEXT)")
        self.con.execute("CREATE TABLE rad_history(ts REAL,room TEXT,mode TEXT,goal REAL,valve REAL,rh REAL)")
        day = dt.date(2026, 12, 28)
        self.start = dt.datetime.combine(day, dt.time(7), ZoneInfo("Europe/Bratislava")).timestamp()
        payload = {"last_tick": self.start + 2 * 3600, "active": False, "rooms": {
            "spalna": {"original": 21.0, "manual": False},
            "detska": {"original": 20.0, "manual": True},
        }}
        self.con.execute("INSERT INTO state VALUES(?,?)", ("noc_radiatory", json.dumps(payload)))

    def add(self, offset, room, goal):
        self.con.execute("INSERT INTO rad_history VALUES(?,?,?,?,?,?)",
                         (self.start + offset, room, "heat", goal, 0, 50))
        self.con.commit()

    def run_audit(self):
        return restore_audit.audit(self.path, "2026-12-28")

    def test_observed_manual_and_read_only(self):
        self.add(20 * 60, "spalna", 21.0)
        before = self.path.stat().st_mtime_ns
        result = self.run_audit()
        self.assertEqual([x["status"] for x in result["rooms"]], ["observed", "manual"])
        self.assertFalse(result["causal_inference"])
        self.assertTrue(result["read_only"])
        self.assertEqual(before, self.path.stat().st_mtime_ns)

    def test_late_and_missing(self):
        self.add(90 * 60, "climate.spalna_radiator", 21.0)
        result = self.run_audit()
        self.assertEqual([x["status"] for x in result["rooms"]], ["late", "manual"])
        self.assertIsNone(result["rooms"][1]["matching_observation"])

    def test_no_original_means_no_claim_of_observation(self):
        self.con.execute("UPDATE state SET v=? WHERE k='noc_radiatory'", (json.dumps({"last_tick": self.start}),))
        self.add(10 * 60, "spalna", 21.0)
        result = self.run_audit()
        self.assertEqual(result["rooms"][0]["status"], "missing")


if __name__ == "__main__":
    unittest.main()
