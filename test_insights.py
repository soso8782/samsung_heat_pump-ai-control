"""Deterministic tests for sensor isolation, energy accounting and advisory models."""
import datetime
import json
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

import abtest
import collector
import common
import diagnostika
import energia
import meranie
import model_domu
import stats

NOW = 1800000000


class Sensors(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cfg = {"TC_DB": self.temp.name + "/tc.db"}
        with patch.object(collector, "DB", self.cfg["TC_DB"]):
            self.c = collector.db()
        self.addCleanup(self.c.close)
        for obj in (collector.state, collector.seen_at, collector.mqtt_ts):
            p = patch.dict(obj, clear=True)
            p.start()
            self.addCleanup(p.stop)

    def push(self, text, value, age=0, domain="sensor"):
        collector.on_state(self.c, {"name": text, "value": value, "domain": domain}, received=NOW - age)

    def test_silent_flow_does_not_repeat_with_fresh_current(self):
        self.push("Prietok vody (NASA)", 16.5, 3600)
        self.push("Prúd kompresora (CT1)", 4.0, 3600)
        self.push("Prúd kompresora (CT1)", 2.0)
        self.push("Vysoký tlak", None)
        self.push("Odmrazovanie", False, domain="binary_sensor")
        rows, health = collector.snapshot(NOW)
        self.assertNotIn((NOW, "Prietok vody (NASA)", 16.5), rows)
        self.c.executemany("INSERT INTO samples VALUES(?,?,?)", rows)
        self.c.executemany("INSERT INTO meta VALUES(?,?)", [("freshness", json.dumps(health)), ("last_sample", str(NOW))])
        self.c.commit()
        data = diagnostika.read(self.cfg, NOW)
        self.assertEqual(data["hodnoty"], {"prud": 2, "odmraz": False})
        self.assertEqual(data["quality"]["prietok"]["state"], "stale")
        self.assertEqual(data["quality"]["vysoky_tlak"]["state"], "offline")
        self.assertEqual(data["quality"]["prud"]["state"], "ok")
        self.assertEqual(data["quality"]["eev"]["state"], "unknown")
        self.assertFalse(diagnostika.read(self.cfg, NOW + 180)["hodnoty"])

    def test_unchanged_value_refreshed(self):
        for age in (500, 60):
            self.push("Prietok vody (NASA)", 16.5, age)
        self.assertEqual(collector.snapshot(NOW)[0], [(NOW, "Prietok vody (NASA)", 16.5)])

    def test_invalid_floats(self):
        for v in (float("inf"), float("nan"), None, "unknown"):
            self.push("Prúd kompresora (CT1)", v)
            self.assertEqual(collector.snapshot(NOW)[0], [])

    def test_external_meter_time_and_units(self):
        data = {"state": "1.25", "attributes": {"unit_of_measurement": "kW"},
                "last_updated": datetime.datetime.fromtimestamp(NOW, datetime.timezone.utc).isoformat()}
        self.assertEqual(meranie.parse(data, "PUMP_METER_ENTITY", NOW), (1250, NOW))
        self.assertIsNone(meranie.parse(data, "PUMP_METER_ENTITY", NOW+180))
        data["attributes"]["unit_of_measurement"] = "kWh"
        with self.assertRaises(KeyError):
            meranie.parse(data, "PUMP_METER_ENTITY", NOW)

    def test_meter_configuration(self):
        d = energia.settings({})
        self.assertEqual(energia.validate(d), d)
        for bad in ({"PUMP_SOURCE": "meter"}, {"SOLAR_ENTITY": "sensor.x\nADMIN=1"},
                    {"PUMP_HEAT": "unknown"}, {"BOOSTER_HEATER_KW": "nan"},
                    {"INSULATION_DATE": "x"}, {"EXTRA": "x"}):
            with self.assertRaises(ValueError):
                energia.validate({**d, **bad})
        d.update(PUMP_SOURCE="meter", PUMP_METER_ENTITY="sensor.heat_pump", BACKUP_HEATER_KW="3,5")
        self.assertEqual(energia.validate(d)["BACKUP_HEATER_KW"], "3.5")


class Energy(unittest.TestCase):
    point = dict(meter=1000, nasa=900, estimate=700, prietok=15, tw2=34, tw1=30,
                 tank=0, frekvencia=35, odmraz=0, dohrev_kur=0, dohrev_tuv=0)

    def calculate(self, rows, **overrides):
        cfg = {"PUMP_SOURCE": "meter", "PUMP_HEAT": "flow", **overrides}
        return energia.summarize(cfg, [(i*60, p) for i,p in enumerate(rows)],
                                 0, (len(rows)-1)*60, k=1.5)

    def test_measured_cop_without_double_calibration(self):
        d = self.calculate([self.point]*61)
        self.assertEqual(d["kwh"], 1)
        self.assertEqual(d["totals"]["estimate"], 1.05)
        self.assertEqual(d["heat"], 4.186)
        self.assertEqual(d["cop"], 4.19)
        self.assertEqual(d["split"]["room"], 1.0)

    def test_split_defrost_and_starts(self):
        rows = [dict(self.point, frekvencia=0)]*5 + [self.point]*35 + [dict(self.point, tank=1)]*10
        rows += [dict(self.point, odmraz=1, faza=3, vymennik=-8, tw2=26)]*10 + [self.point]
        d = self.calculate(rows)
        self.assertEqual(d["starts"], 1)
        self.assertEqual(d["defrost"][0]["s"], 600)
        self.assertEqual(d["defrost"][0]["wh"], 167)
        self.assertEqual(d["defrost"][0]["phases"], [3])
        self.assertEqual(d["defrost"][0]["min_hx"], -8)
        self.assertFalse(d["defrost"][0]["open"])
        self.assertEqual(d["cop"], round(4.186*35/55, 2))
        self.assertAlmostEqual(sum(d["split"].values()), 1, places=2)

    def test_missing_meter_is_unknown(self):
        data = dict(self.point)
        del data["meter"]
        d = self.calculate([data]*61)
        self.assertIsNone(d["kwh"])
        self.assertIsNone(d["cop"])
        self.assertEqual(d["coverage"]["meter"], 0)

    def test_no_splicing_or_extrapolating(self):
        partial = dict(self.point)
        del partial["meter"]
        d = self.calculate([self.point]*31+[partial]*30)
        self.assertEqual(d["kwh"], 0.5)
        self.assertEqual(d["coverage"]["meter"], 50)
        self.assertIsNone(d["cop"])
        d = energia.summarize({}, [(0,self.point), (7200,self.point)], 0,7200)
        self.assertIsNone(d["kwh"])
        self.assertIsNone(d["starts"])

    def test_heater_cost_is_separate(self):
        d = self.calculate([dict(self.point,dohrev_tuv=1)]*61, BOOSTER_HEATER_KW="3")
        self.assertEqual(d["kwh"], 1)
        self.assertEqual(d["heaters"]["dohrev_tuv"]["kwh"], 3)
        self.assertIsNone(d["cop"])

    def test_nasa_separate_scope_and_invalid_flow(self):
        d = self.calculate([dict(self.point, prietok=6553.5)]*61,PUMP_SOURCE="nasa")
        self.assertEqual(d["kwh"], 0.9)
        self.assertIsNone(d["cop"])
        d = self.calculate([dict(self.point,tepelny_vykon=3600)]*61,PUMP_SOURCE="nasa",PUMP_HEAT="nasa_heat")
        self.assertEqual(d["cop"],4)

    def test_savings_only_finished_with_uncertainty(self):
        with tempfile.TemporaryDirectory() as tmp:
            cfg = {"AGENT_DB":tmp+"/agent.db"}
            st = {"status":"running", "result":{"uspora_pct":12,"neistota_pct":2}}
            with closing(common.adb(cfg)) as c:
                abtest.save(c,st)
                self.assertIsNone(energia.savings(cfg))
                st["status"]="done"
                abtest.save(c,st)
                self.assertEqual(energia.savings(cfg)["pct"],12)


class Analytics(unittest.TestCase):
    def test_trend_needs_history_and_matching_operation(self):
        standard = {"tank":0,"odmraz":0,"vonku":2,"frekvencia":40,"prud":3}
        history = [(NOW-i*86400-j*300,standard) for i in range(4,36) for j in range(6)]
        recent = [(NOW-j*300,dict(standard,prud=5)) for j in range(48)]
        self.assertFalse(diagnostika.compare(recent,NOW)["metrics"])
        metric = diagnostika.compare(history+recent,NOW)["metrics"][0]
        self.assertTrue(metric["alert"])
        for change in ({"tank":1},{"odmraz":1},{"vonku":20},{"frekvencia":90}):
            self.assertFalse(diagnostika.compare(history+[(ts,dict(p,**change)) for ts,p in recent],NOW)["metrics"])

    def test_regulation_advice_and_insulation(self):
        rows = [{"ts":NOW-i*3600, "n":60, "vonku":0, "ref":22, "room":21 if i>=120 else 22,
                 "beh_min":60, "tuv_min":0,"kurenie_min":60,"q_kwh":3.3,"tw2":35, "ciel":22 if i%3==0 else 21}
                for i in reversed(range(240))]
        args = (rows,{},{"ref":"Ref","room":"Room"},"ref",NOW-120*3600)
        d = model_domu.learn(*args)
        self.assertEqual(d["loss"],150)
        self.assertEqual(d["bands"][0]["step"],-0.5)
        self.assertEqual(d["rooms"][1]["diff"],1)
        self.assertIsNone(model_domu.learn(*args,blocked=True)["bands"][0]["step"])
        self.assertFalse(model_domu.learn(rows[::2],{},{},"ref")["bands"])


if __name__ == "__main__":
    unittest.main()
