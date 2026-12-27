import os
import sqlite3
import tempfile
import unittest


import cykly
import stats


class DailyBreakdown(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        c = sqlite3.connect(self.path)
        c.executescript("CREATE TABLE samples(ts INTEGER, entity TEXT, value REAL); CREATE TABLE events(ts INTEGER, entity TEXT, new TEXT, text TEXT, kind TEXT);")
        c.commit()
        c.close()
        self.cfg = {"TC_DB": self.path}
        self.entities = stats.VALVE, stats.DEFROST
        self.old = stats.TC.copy()
        stats.TC["freq"] = "freq"
        stats.VALVE, stats.DEFROST = "valve", "defrost"
        self.addCleanup(self.cleanup)

    def cleanup(self):
        stats.VALVE, stats.DEFROST = self.entities
        stats.TC.clear()
        stats.TC.update(self.old)
        for p in (self.path, self.path + "-wal", self.path + "-shm"):
            if os.path.exists(p):
                os.unlink(p)

    def put(self, rows, events=()):
        c = sqlite3.connect(self.path)
        c.executemany("INSERT INTO samples VALUES(?,?,?)", [(t, "freq", v) for t, v in rows])
        c.executemany("INSERT INTO events VALUES(?,?,?,?,?)", [(t, ent, val, "", "") for t, ent, val in events])
        c.commit()
        c.close()

    def test_repeated_short_pauses_are_exclusive(self):
        rows = [(0, 0), (60, 30), (120, 0), (180, 0), (240, 0),
                (300, 30), (360, 0), (420, 0), (480, 0), (540, 30),
                (600, 0), (660, 0), (720, 0), (780, 0), (840, 0), (900, 0),
                (960, 30), (1020, 0)]
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF")])
        out = cykly.breakdown(self.cfg, 0, 1800)
        self.assertEqual((out["total"], out["short"], out["repeated"], out["normal"], out["unknown"]), (4, 0, 2, 1, 1))
        self.assertEqual([e["kind"] for e in out["events"]], ["unknown", "repeated", "repeated", "normal"])
        self.assertEqual(out["run"], 4)

    def test_defrost_window_and_tank_state(self):
        self.put([(0, 0), (60, 25), (120, 0), (600, 0), (660, 25), (720, 0)],
                 [(0, "valve", "Room"), (0, "defrost", "ON"), (120, "defrost", "OFF"), (600, "valve", "Tank")])
        out = cykly.breakdown(self.cfg, 0, 1200)
        self.assertEqual((out["defrost"], out["dhw"], out["total"]), (1, 1, 2))
        self.assertEqual([e["kind"] for e in out["events"]], ["defrost", "dhw"])

    def test_missing_data_and_midnight(self):
        self.put([(0, 25), (60, 0), (120, 25), (180, 0), (360, 25)])
        out = cykly.breakdown(self.cfg, 120, 420)
        self.assertEqual(out["events"], [{"ts": 120, "kind": "short", "pause": 60}])

    def test_empty_range(self):
        out = cykly.breakdown(self.cfg, 100, 100)
        self.assertEqual(out["total"], 0)
        self.assertEqual(out["events"], [])


if __name__ == "__main__":
    unittest.main()
