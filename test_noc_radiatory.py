"""Tests for the watchdog-driven radiator night controller."""
import json
import sqlite3
import unittest
from unittest import mock

import noc_radiatory as nr


class RadiatorTests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(":memory:")
        self.db.execute("CREATE TABLE state(k TEXT PRIMARY KEY, v TEXT)")
        self.cfg = {"HA_URL": "http://ha.local:8123", "HA_TOKEN": "token", "DRY_RUN": "0"}
        self.live = {"climate.spalna_radiator": 21.0, "climate.detska_radiator": 20.0}
        self.modes = {k: "heat" for k in self.live}
        self.writes = []
        def read(cfg, entity):
            return self.live[entity], self.modes[entity]
        def write(cfg, entity, target):
            self.writes.append((entity, target))
            self.live[entity] = target
        self.read_patch = mock.patch.object(nr, "_read", side_effect=read)
        self.write_patch = mock.patch.object(nr, "_write", side_effect=write)
        self.auth_patch = mock.patch.object(nr.ha_auth, "check")
        self.read_patch.start(); self.write_patch.start(); self.auth_patch.start()
        self.addCleanup(self.read_patch.stop)
        self.addCleanup(self.write_patch.stop)
        self.addCleanup(self.auth_patch.stop)

    def tearDown(self):
        self.db.close()

    def test_active_saves_baseline_before_lowering_and_duplicate_tick_is_idempotent(self):
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertEqual(self.writes, [("climate.spalna_radiator", 18.0), ("climate.detska_radiator", 19.0)])
        st = nr.status(self.db)
        self.assertEqual(st["rooms"]["spalna"]["original"], 21.0)
        self.assertEqual(st["rooms"]["spalna"]["applied"], 18.0)
        nr.tick(self.cfg, self.db, 1800000060, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertEqual(len(self.writes), 2)

    def test_restore_when_inactive(self):
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        nr.tick(self.cfg, self.db, 1800000060, False, {})
        self.assertEqual(self.live, {"climate.spalna_radiator": 21.0, "climate.detska_radiator": 20.0})
        state = nr.status(self.db)
        self.assertEqual(state["rooms"], {})
        self.assertEqual(len(state["restore_audit"]), 2)
        self.assertEqual(state["restore_audit"][0]["confirmation"], "readback_observed")
        self.assertTrue(state["restore_audit"][0]["write_acknowledged"])

    def test_restore_keeps_the_original_entity_if_mapping_changes(self):
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        remapped = dict(self.cfg, RADIATOR_SPALNA="climate.replacement")
        nr.tick(remapped, self.db, 1800000060, False, {})
        self.assertIn(("climate.spalna_radiator", 21.0), self.writes)
        self.assertNotIn("climate.replacement", [entity for entity, _ in self.writes])
        self.assertEqual(nr.status(self.db)["rooms"], {})

    def test_already_restored_target_is_observed_without_write_ack(self):
        nr._save(self.db, {"active": True, "rooms": {"spalna": {
            "original": 21.0, "applied": 21.0, "owned": True,
            "entity": "climate.spalna_radiator",
        }}})
        nr.tick(self.cfg, self.db, 1800000060, False, {})
        event = nr.status(self.db)["restore_audit"][0]
        self.assertEqual(event["confirmation"], "readback_observed")
        self.assertFalse(event["write_acknowledged"])
        self.assertNotIn(("climate.spalna_radiator", 21.0), self.writes)

    def test_restore_audit_retention_is_bounded(self):
        state = {"restore_audit": [{"ts": 1800000000 + i, "room": "spalna"} for i in range(100)]}
        nr._record_restore(state, 1800000200, "spalna", "climate.spalna_radiator", 21, True)
        self.assertEqual(len(state["restore_audit"]), nr._RESTORE_AUDIT_MAX_EVENTS)
        self.assertEqual(state["restore_audit"][-1]["target"], 21.0)

    def test_manual_edit_relinquishes_ownership_and_is_not_restored(self):
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.live["climate.spalna_radiator"] = 22.5
        nr.tick(self.cfg, self.db, 1800000060, True, {"bedroom": 17.0, "kids": 19.0})
        self.assertEqual(self.live["climate.spalna_radiator"], 22.5)
        self.assertFalse(nr.status(self.db)["rooms"]["spalna"]["owned"])
        nr.tick(self.cfg, self.db, 1800000120, False, {})
        self.assertEqual(self.live["climate.spalna_radiator"], 22.5)

    def test_read_failure_keeps_snapshot_and_retries(self):
        self.read_patch.stop()
        failed = {"climate.spalna_radiator": False}
        def flaky_read(cfg, entity):
            if entity == "climate.spalna_radiator" and not failed[entity]:
                failed[entity] = True
                raise OSError("offline")
            return self.live[entity], self.modes[entity]
        self.read_patch = mock.patch.object(nr, "_read", side_effect=flaky_read)
        self.read_patch.start()
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertIn("offline", nr.status(self.db)["errors"]["spalna"])
        nr.tick(self.cfg, self.db, 1800000060, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertIn(("climate.spalna_radiator", 18.0), self.writes)

    def test_confirmation_accepts_delayed_update(self):
        with mock.patch.object(nr, "_read", side_effect=[(30, "heat"), (22, "heat")]) as read, mock.patch.object(nr.time, "sleep"):
            self.assertTrue(nr._confirmed(self.cfg, "climate.example", 22))
            self.assertEqual(read.call_count, 2)

    def test_delayed_night_readback_survives_morning_outage(self):
        targets = {"bedroom": 18, "kids": 19}
        with mock.patch.object(nr, "_confirmed", return_value=False):
            nr.tick(self.cfg, self.db, 1800000000, True, targets)
        with mock.patch.object(nr, "_read", side_effect=OSError("network down")):
            nr.tick(self.cfg, self.db, 1800000060, False, targets)
        self.assertTrue(nr.status(self.db)["rooms"]["spalna"]["restoring"])
        self.live["climate.detska_radiator"] = 20.5
        nr.tick(self.cfg, self.db, 1800000120, False, targets)
        self.assertEqual(self.live["climate.spalna_radiator"], 21)
        self.assertEqual(self.live["climate.detska_radiator"], 20.5)
        self.assertEqual(nr.status(self.db)["rooms"], {})

    def test_dry_run_never_writes(self):
        self.cfg["DRY_RUN"] = "1"
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertEqual(self.writes, [])
        self.assertEqual(nr.status(self.db)["rooms"]["spalna"]["dry_run_target"], 18.0)

    def test_non_heat_mode_is_skipped(self):
        self.modes["climate.spalna_radiator"] = "off"
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertEqual(self.writes, [("climate.detska_radiator", 19.0)])

    def test_entities_are_restricted_to_configured_room_pair(self):
        self.cfg["RADIATOR_SPALNA"] = "climate.some_other_room"
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        self.assertEqual(self.writes, [("climate.detska_radiator", 19.0)])

    def test_status_is_json_serializable(self):
        nr.tick(self.cfg, self.db, 1800000000, True, {"bedroom": 18.0, "kids": 19.0})
        json.dumps(nr.status(self.db))


if __name__ == "__main__":
    unittest.main()
