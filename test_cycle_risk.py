import os
import sqlite3
import tempfile
import unittest
import datetime
from unittest import mock

import cycle_risk
import replay_cycle_risk
import stats


class CycleRiskTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        c = sqlite3.connect(self.path)
        c.executescript("CREATE TABLE samples(ts INTEGER, entity TEXT, value REAL); CREATE TABLE events(ts INTEGER, entity TEXT, new TEXT, text TEXT, kind TEXT);")
        c.close()
        self.cfg = {"TC_DB": self.path}
        self.old = (stats.TC.copy(), stats.VALVE, stats.DEFROST, stats.THERMOSTAT)
        stats.TC = {"freq": "freq", "tw2": "tw2", "wl": "wl"}
        stats.VALVE, stats.DEFROST, stats.THERMOSTAT = "valve", "defrost", "thermostat"
        self.addCleanup(self.cleanup)

    def cleanup(self):
        stats.TC, stats.VALVE, stats.DEFROST, stats.THERMOSTAT = self.old
        for suffix in ("", "-wal", "-shm"):
            if os.path.exists(self.path + suffix):
                os.unlink(self.path + suffix)

    def put(self, rows, events=()):
        c = sqlite3.connect(self.path)
        c.executemany("INSERT INTO samples VALUES(?,?,?)", [(t, ent, v) for t, vals in rows.items() for ent, v in vals.items()])
        c.executemany("INSERT INTO events VALUES(?,?,?,?,?)", [(t, ent, val, "", "") for t, ent, val in events])
        c.commit()
        c.close()

    def test_short_restart_scored_with_past_only_target_signal(self):
        rows = {0: {"freq": 30, "tw2": 35, "wl": 36},
                60: {"freq": 30, "tw2": 35.2, "wl": 36},
                120: {"freq": 30, "tw2": 35.3, "wl": 36},
                180: {"freq": 0, "tw2": 35.0, "wl": 36},
                240: {"freq": 0, "tw2": 34.8, "wl": 36},
                300: {"freq": 0, "tw2": 34.5, "wl": 36},
                360: {"freq": 30, "tw2": 35, "wl": 36},
                420: {"freq": 0, "tw2": 35, "wl": 36}}
        rows.update({t: {"freq": 0, "tw2": 34, "wl": 36} for t in range(480, 1861, 60)})
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF"),
                        (0, "thermostat", "off"), (300, "thermostat", "on")])
        out = cycle_risk.report(self.cfg, 0, 480)
        self.assertEqual(out["evaluation"], {"signals": 1, "hits": 1, "false_positives": 0, "pending": 0, "hit_rate": 1.0,
                                             "detected_restarts": 0, "missed_restarts": 0, "recall": None})
        self.assertEqual(out["signals"][0]["ts"], 0)
        self.assertEqual(out["hits"][0]["restart_ts"], 360)
        self.assertEqual(out["hits"][0]["lead_time_seconds"], 360)
        self.assertEqual(out["coverage"]["fraction"], 1.0)

    def test_dhw_and_defrost_short_starts_are_not_outcomes(self):
        rows = {0: {"freq": 25, "tw2": 35, "wl": 36},
                60: {"freq": 0, "tw2": 35, "wl": 36},
                120: {"freq": 0, "tw2": 35, "wl": 36},
                180: {"freq": 0, "tw2": 35, "wl": 36},
                240: {"freq": 25, "tw2": 35, "wl": 36},
                300: {"freq": 25, "tw2": 35, "wl": 36},
                360: {"freq": 0, "tw2": 35, "wl": 36},
                420: {"freq": 0, "tw2": 35, "wl": 36},
                480: {"freq": 25, "tw2": 35, "wl": 36}}
        rows.update({t: {"freq": 0, "tw2": 34, "wl": 36} for t in range(540, 2401, 60)})
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "ON"),
                        (120, "defrost", "OFF"), (120, "valve", "Tank"), (300, "valve", "Tank")])
        out = cycle_risk.report(self.cfg, 0, 600)
        self.assertEqual(out["evaluation"]["hits"], 0)
        self.assertEqual(out["false_positives"], [])
        self.assertEqual(out["signals"], [])

    def test_recall_counts_short_restarts_with_complete_history(self):
        rows = {t: {"freq": 30, "tw2": 32, "wl": 36} for t in range(0, 3601, 60)}
        rows[1800]["freq"] = 0
        rows[2400]["freq"] = 0
        rows[2340]["tw2"] = 36
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF")])
        r = cycle_risk.report(self.cfg, 0, 3600)["evaluation"]
        self.assertEqual((r["detected_restarts"], r["missed_restarts"], r["recall"]), (1, 1, .5))

    def test_restart_after_data_gap_does_not_count_as_missed(self):
        rows = {t: {"freq": 30, "tw2": 32, "wl": 36} for t in range(0, 3601, 60)}
        rows[1800]["freq"] = 0
        del rows[600]["wl"]
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF")])
        r = cycle_risk.report(self.cfg, 0, 3600)["evaluation"]
        self.assertEqual((r["detected_restarts"], r["missed_restarts"], r["recall"]), (0, 0, None))

    def test_empty_and_insufficient_telemetry(self):
        self.assertEqual(cycle_risk.report(self.cfg, 5, 5)["signals"], [])
        self.put({0: {"freq": 20, "tw2": 35}})
        out = cycle_risk.report(self.cfg, 0, 60)
        self.assertEqual(out["coverage"]["eligible_minutes"], 0)
        self.assertEqual(out["evaluation"]["signals"], 0)

    def test_approaching_variant_uses_only_complete_past_window(self):
        rows = {t: {"freq": 30, "tw2": 34 + min(t, 300) / 300, "wl": 36}
                for t in range(0, 2101, 60)}
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF")])
        base = cycle_risk.report(self.cfg, 300, 600)
        trend = cycle_risk.report(self.cfg, 300, 600, require_approaching=True)
        self.assertEqual([s["ts"] for s in base["signals"]], [300])
        self.assertEqual([s["ts"] for s in trend["signals"]], [300])

        # A constant offset has no qualifying five-minute history, including
        # at the first point in the requested interval.
        flat = {t: {"freq": 30, "tw2": 35, "wl": 36} for t in range(0, 2101, 60)}
        self.put(flat, [(0, "valve", "Room"), (0, "defrost", "OFF")])
        self.assertEqual(cycle_risk.report(self.cfg, 300, 600, require_approaching=True)["signals"], [])

    def test_demand_transition_water_variant_requires_past_transition_and_water_approach(self):
        # Demand drops at t=240. At t=300 the offset has fallen by 0.4 C over
        # five minutes, and all evidence required by the candidate is present.
        rows = {t: {"freq": 30, "tw2": 35.0 + (t / 300) * .4, "wl": 36}
                for t in range(0, 2101, 60)}
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF"),
                        (0, "thermostat", "on"), (240, "thermostat", "off")])
        result = cycle_risk.report(self.cfg, 300, 360,
                                   require_recent_demand_off=True,
                                   require_approaching=True)
        self.assertEqual([s["ts"] for s in result["signals"]], [300])

        # A demand-off transition after the sample cannot leak backward.
        c = sqlite3.connect(self.path)
        c.execute("DELETE FROM events")
        c.commit()
        c.close()
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF"),
                        (0, "thermostat", "on"), (360, "thermostat", "off")])
        result = cycle_risk.report(self.cfg, 300, 360,
                                   require_recent_demand_off=True,
                                   require_approaching=True)
        self.assertEqual(result["signals"], [])

    def test_demand_transition_candidate_rejects_stale_or_missing_transition(self):
        rows = {t: {"freq": 30, "tw2": 34 + min(t, 300) * .4 / 300, "wl": 36}
                for t in range(0, 2401, 60)}
        self.put(rows, [(0, "valve", "Room"), (0, "defrost", "OFF"),
                        (0, "thermostat", "on"), (0, "thermostat", "off")])
        out = cycle_risk.report(self.cfg, 1200, 1260,
                                require_recent_demand_off=True,
                                require_approaching=True)
        self.assertEqual(out["signals"], [])

    def test_replay_runs_each_variant_in_chronological_order_against_baseline(self):
        today = datetime.date(2025, 1, 9)
        calls = []

        def fake_bounds(day):
            return (datetime.date.fromisoformat(day) - datetime.date(1970, 1, 1)).days, 0

        def fake_report(cfg, start, end, **options):
            calls.append((options, start))
            return {"evaluation": {"hits": 1, "false_positives": 0, "pending": 0,
                                    "detected_restarts": 1, "missed_restarts": 0}}

        with mock.patch.object(replay_cycle_risk.casova_os, "_bounds", side_effect=fake_bounds), \
             mock.patch.object(replay_cycle_risk.cycle_risk, "report", side_effect=fake_report):
            result = replay_cycle_risk.replay(self.cfg, 8, today=today)
        self.assertEqual(result["day_order"], "oldest_to_newest")
        baseline_calls = [ts for options, ts in calls if options == {}]
        trend_calls = [ts for options, ts in calls if options == {"require_approaching": True}]
        self.assertEqual(baseline_calls, sorted(baseline_calls))
        self.assertEqual(trend_calls, baseline_calls)
        self.assertIn("approaching_target", result["holdout_days"])


if __name__ == "__main__":
    unittest.main()
