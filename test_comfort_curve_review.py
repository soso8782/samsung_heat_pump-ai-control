from contextlib import redirect_stdout
from io import StringIO
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

import comfort_curve_review as review


class ComfortCurveReviewTests(unittest.TestCase):
    CURVE = [[-10, 40], [10, 30]]

    def rows(self, count=60):
        return [{"ts": i * 3600, "vonku": -8 + i * 16 / (count - 1),
                 "wl": 39 - i * 8 / (count - 1), "room_c": 20.0 + (i % 3) * .1,
                 "target_c": 20, "n": 60} for i in range(count)]

    def test_chronological_holdout_and_descriptive_only(self):
        rows = self.rows()
        result = review.review(rows, self.CURVE)
        self.assertEqual(result["status"], "evaluated")
        self.assertLess(result["holdout_from"], result["holdout_to"])
        self.assertEqual(result["holdout"]["scored_count"], result["holdout_count"])
        self.assertEqual(result["holdout"]["room_coverage"], 1.0)
        self.assertEqual(result["review_status"], "descriptive_holdout_available")
        self.assertFalse(result["causal_claim"])
        self.assertIsNone(result["change_recommendation"])

    def test_read_only_db_filter_and_actual_room(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "stats.db"
            con = sqlite3.connect(path)
            con.execute("CREATE TABLE hourly(ts INTEGER PRIMARY KEY, vonku REAL, wl REAL, obyvacka REAL, ciel REAL, n INTEGER, tuv_min REAL, odmraz_min REAL)")
            for i, row in enumerate(self.rows()):
                con.execute("INSERT INTO hourly VALUES(?,?,?,?,?,?,?,?)", (row["ts"], row["vonku"], row["wl"], row["room_c"], row["target_c"], 60, 12 if i == 0 else 0, 0))
            con.commit()
            con.close()
            before = path.read_bytes()
            loaded = review.load_hourly(str(path))
            self.assertEqual(len(loaded), 60)
            result = review.review(loaded, self.CURVE, room_column="obyvacka", target_column="ciel")
            self.assertEqual(result["excluded"]["dhw"], 1)
            self.assertEqual(path.read_bytes(), before)
            curve = path.parent / "curve.json"
            curve.write_text(json.dumps(self.CURVE), encoding="utf-8")
            output = StringIO()
            with redirect_stdout(output):
                self.assertEqual(review.main(["--db", str(path), "--curve", str(curve)]), 0)
            self.assertEqual(json.loads(output.getvalue())["holdout"]["room_coverage"], 1.0)

    def test_evidence_gates_and_curve_range(self):
        short = review.review(self.rows(20), self.CURVE)
        self.assertEqual(short["status"], "insufficient_history")
        self.assertEqual(short["review_status"], "withheld_insufficient_evidence")
        rows = self.rows(60)
        for row in rows:
            row["vonku"] = 20
        outside = review.review(rows, self.CURVE)
        self.assertEqual(outside["sample_count"], 0)
        self.assertEqual(outside["excluded"]["outside_curve"], 60)

    def test_bad_curve_rejected(self):
        with self.assertRaises(ValueError):
            review.review(self.rows(), [[0, 30], [0, 31]])


if __name__ == "__main__":
    unittest.main()
