import json
import sqlite3
import sys
import types
import unittest
from unittest.mock import patch

import agent


class LearningCycleTests(unittest.TestCase):
    def test_hourly_trigger_excludes_defrost_and_dhw(self):
        h = {"ts": 3600, "starty": 6}
        br = {"coverage": 60, "total": 6, "defrost": 2, "dhw": 1}
        with patch("cykly.breakdown", return_value=br):
            self.assertFalse(agent._too_many_heating_starts({}, h))
            br["defrost"] = 1
            self.assertTrue(agent._too_many_heating_starts({}, h))

    def test_daily_breakdown_appended_when_coverage_is_reliable(self):
        day = {
            "date": "2026-11-12", "hodin_s_datami": 24, "vonku": 3, "vonku_min": 1, "vonku_max": 5,
            "kwh": 18, "kwh_na_stupen": 1, "beh": 50, "starty": 12, "dt_beh": 4.5, "posun": 1,
            "hod_pod_cielom": 0, "hod_nad_cielom": 0, "hod_posun_na_maxime": 0, "hod_dt_vysoka": 0,
            "fsv2031": 45, "fsv2032": 35, "fsv4013": 20, "max_posun": 3, "ciel_izba": 23,
            "okna_min": 0, "tuv_n": 1, "tuv_min": 30,
        }
        class Cursor:
            def execute(self, *_args):
                return [(json.dumps(day),)]
        cycle_module = types.SimpleNamespace(breakdown=lambda *_: {
            "total": 12, "defrost": 2, "dhw": 1, "normal": 7, "short": 1,
            "repeated": 1, "unknown": 0, "run": 720, "coverage": 1380, "events": [],
        })
        with patch.dict(sys.modules, {"cykly": cycle_module}):
            table, count = agent.days_text({}, Cursor(), n=1, with_today=False, lang="en")
        self.assertEqual(count, 1)
        self.assertIn("start breakdown [starts 12, defrost 2, DHW 1, normal 7", table)
        self.assertIn("coverage min 1380", table)

    def test_partial_coverage_does_not_change_existing_daily_row(self):
        day = {"date": "2026-11-12", "hodin_s_datami": 8, "okna_min": 0, "tuv_n": 0, "tuv_min": 0}
        class Cursor:
            def execute(self, *_args):
                return [(json.dumps(day),)]
        cycle_module = types.SimpleNamespace(breakdown=lambda *_: {"total": 4, "coverage": 100})
        with patch.dict(sys.modules, {"cykly": cycle_module}):
            table, _ = agent.days_text({}, Cursor(), n=1, with_today=False)
        self.assertNotIn("start breakdown", table)

    def test_obsolete_hysteresis_lesson_is_replaced_in_both_languages(self):
        old = ["Many compressor starts are caused by excessive hysteresis.", "The dining room stayed 1.2 C cooler on 12 Nov."]
        en = agent.correct_lessons(old, "en")
        sk = agent.correct_lessons(old, "sk")
        self.assertEqual(len(en), 2)
        self.assertIn("start count alone", en[0])
        self.assertIn("sám osebe", sk[0])
        self.assertEqual(en[1], old[1])

    def test_current_lessons_corrects_without_mutating_stored_json(self):
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE lessons(date TEXT, lessons TEXT, summary TEXT, status TEXT, ts INTEGER)")
        original = ["Many compressor starts are caused by excessive hysteresis."]
        db.execute("INSERT INTO lessons VALUES(?,?,?,?,?)", ("2026-11-12", json.dumps(original), None, "ok", 1))
        _, shown = agent.current_lessons(db, "en")
        stored = json.loads(db.execute("SELECT lessons FROM lessons").fetchone()[0])
        self.assertIn("start count alone", shown[0])
        self.assertEqual(stored, original)
        db.close()


if __name__ == "__main__":
    unittest.main()
