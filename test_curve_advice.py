import sqlite3
import tempfile
import unittest
from pathlib import Path

import curve_advice


class CurveAdviceTests(unittest.TestCase):
    def make_db(self, path):
        con = sqlite3.connect(path)
        con.execute("CREATE TABLE hourly(ts INTEGER PRIMARY KEY, vonku REAL, wl REAL, tuv_min REAL, odmraz_min REAL, n INTEGER, beh_min REAL)")
        for i in range(80):
            outdoor = -8 + (i % 8) if i % 2 == 0 else 6 + (i % 8)
            con.execute("INSERT INTO hourly VALUES(?,?,?,?,?,?,?)", (i * 3600, outdoor, 30 - .5 * outdoor, 0, 0, 60, 30))
        con.execute("UPDATE hourly SET tuv_min=12 WHERE ts=0")
        con.execute("UPDATE hourly SET odmraz_min=5 WHERE ts=3600")
        con.commit()
        con.close()

    def test_filters_holdout_read_only_and_interpolation_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "stats.db"
            self.make_db(db)
            before = db.read_bytes()
            result = curve_advice.report({"STATS_DB": str(db)})
            self.assertTrue(result["read_only"])
            self.assertEqual(result["excluded"]["dhw"], 1)
            self.assertEqual(result["excluded"]["defrost"], 1)
            self.assertEqual(result["sample_count"], 78)
            self.assertEqual(result["history_days"], 60)
            self.assertEqual(result["bands"]["cold"]["evaluation"]["baseline"]["status"], "evaluated")
            self.assertGreater(result["bands"]["cold"]["evaluation"]["baseline"]["coverage_pct"], 0)
            for name in ("cold", "mild"):
                band = result["bands"][name]
                self.assertTrue(band["recommendation"])
                recommended = [p["outdoor_c"] for p in band["observed_setpoints"]]
                con = sqlite3.connect(db)
                threshold = "<=0" if name == "cold" else ">0"
                lo, hi = con.execute("SELECT min(vonku), max(vonku) FROM hourly WHERE vonku %s" % threshold).fetchone()
                con.close()
                self.assertEqual(recommended, sorted(recommended))
                self.assertGreaterEqual(min(recommended), lo)
                self.assertLessEqual(max(recommended), hi)
                self.assertIsNone(band["adjusted_setpoints"])
                self.assertEqual(band["evaluation"]["adjusted"]["status"], "withheld")
            self.assertEqual(db.read_bytes(), before)

    def test_quality_and_heating_filters(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "stats.db"
            self.make_db(db)
            con = sqlite3.connect(db)
            con.execute("UPDATE hourly SET n=10 WHERE ts=2*3600")
            con.execute("UPDATE hourly SET beh_min=0 WHERE ts=3*3600")
            con.commit()
            con.close()
            result = curve_advice.report({"STATS_DB": str(db)})
            self.assertEqual(result["sample_count"], 76)
            self.assertEqual(result["excluded"]["invalid"], 2)

    def test_sixty_day_window_uses_newest_hour(self):
        with tempfile.TemporaryDirectory() as directory:
            db = Path(directory) / "stats.db"
            self.make_db(db)
            con = sqlite3.connect(db)
            newest = 61 * 86400
            con.execute("INSERT INTO hourly VALUES(?,?,?,?,?,?,?)", (newest, 10, 25, 0, 0, 60, 30))
            con.commit()
            con.close()
            result = curve_advice.report({"STATS_DB": str(db)})
            self.assertEqual(result["sample_count"], 57)

    def test_missing_database_is_safe_and_bilingual(self):
        with tempfile.TemporaryDirectory() as directory:
            result = curve_advice.report({"STATS_DB": str(Path(directory) / "missing.db")})
            self.assertEqual(result["status"], "insufficient_history")
            self.assertTrue(result["status_sk"])
            self.assertIsNone(result["bands"]["cold"]["recommendation"])


if __name__ == "__main__":
    unittest.main()
