"""Assignment tests with a local database and mocked Home Assistant inventory."""
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import common
import contacts
import noc_radiatory
import profil
import sensor_setup


class SensorSetupTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.cfg = {"AGENT_DB": str(Path(directory.name) / "agent.db")}
        profile_file = str(Path(directory.name) / "profile.json")
        self.addCleanup(profil._cache.pop, profile_file, None)
        self.enterContext(patch.object(profil, "PROFILE_FILE", profile_file))
        self.assertEqual(profil.save(profil.default()), [])
        self.enterContext(patch.object(sensor_setup, "S", profil.esp_s()))
        self.devices = [{"id": "sensor.room", "kind": "temperature", "name": "Room"},
                        {"id": "climate.bedroom", "kind": "radiator", "name": "Valve"}]
        self.enterContext(patch.object(sensor_setup, "catalog", return_value=self.devices))

    def assign(self, room, kind, entity):
        return sensor_setup.assign(self.cfg, {"room": room, "kind": kind, "entity": entity}, "en")

    def test_temperature_sets_primary_sensor_and_preserves_fallbacks(self):
        prior = next(r for r in profil.load()["izby"] if r["kluc"] == "spalna")["ha"]
        code, result = self.assign("spalna", "temperature", "sensor.room")
        self.assertEqual(code, 200)
        self.assertFalse(result["restart_required"])
        updated = next(r for r in profil.load()["izby"] if r["kluc"] == "spalna")
        self.assertEqual(updated["ha"], ["sensor.room", *prior])
        self.assertTrue(updated["ha_live"])
        self.assertEqual(self.assign("spalna", "temperature", "sensor.room")[0], 200)

    def test_new_temperature_series_requires_service_restart(self):
        profile = profil.load()
        room = next(r for r in profile["izby"] if r["kluc"] == "spalna")
        room["esp"] = "Izba Spálňa (Zigbee)"
        self.assertEqual(profil.save(profile), [])
        with patch.object(sensor_setup, "S", profil.esp_s()):
            code, result = self.assign("spalna", "temperature", "sensor.room")
            self.assertEqual(code, 200)
            self.assertTrue(result["restart_required"])

    def test_reference_assignment_does_not_switch_control_source(self):
        ref = profil.reference_room()
        code, result = self.assign(ref, "temperature", "sensor.room")
        self.assertEqual(code, 200)
        self.assertTrue(result["reference"])
        self.assertFalse(result["restart_required"])
        self.assertEqual(profil.esp_s(), sensor_setup.S)

    def test_window_is_added_and_monitored_in_selected_room(self):
        contact = {"id": "binary_sensor.window", "name": "Window",
                   "dc": "window", "state": "off"}
        with patch.object(contacts, "fetch", return_value=[contact]):
            self.assertEqual(self.assign("spalna", "window", contact["id"])[0], 200)
        with closing(common.adb(self.cfg)) as db:
            group = next(group for group in contacts.tree(db)[0] if group["room"] == "spalna")
        self.assertEqual(group["sensors"][0]["entity_id"], contact["id"])
        self.assertTrue(group["sensors"][0]["enabled"])

    def test_shared_window_override(self):
        eid = "binary_sensor.window"
        contact = {"id": eid, "name": "Window", "dc": "window", "state": "on"}
        with patch.object(contacts, "fetch", return_value=[contact]):
            self.assertEqual(self.assign("spalna", "window", eid)[0], 200)
        since = sensor_setup.assignments(self.cfg)["ventilation"][0]["since"]
        body = dict(action="ignore_window", entity_id=eid, since=since, ignore=True)
        self.assertEqual(sensor_setup.assign(self.cfg, body, "sk")[0], 200)
        with closing(common.adb(self.cfg)) as db:
            self.assertFalse(contacts.open_now(db))
            self.assertTrue(contacts.ignore_open(db, eid, since, False))
            self.assertFalse(sensor_setup.assignments(self.cfg)["ventilation"][0]["ignored"])
            contacts.set_one(db, eid, "off", since + 1)
            contacts.set_one(db, eid, "on", since + 2)
        self.assertEqual(sensor_setup.assign(self.cfg, body, "sk")[0], 409)
        self.assertFalse(sensor_setup.assignments(self.cfg)["ventilation"][0]["ignored"])

    def test_replace_window_turns_off_previous_contact(self):
        old = {"id": "binary_sensor.old", "name": "Old", "dc": "window", "state": "off"}
        new = {"id": "binary_sensor.new", "name": "New", "dc": "window", "state": "on"}
        with patch.object(contacts, "fetch", return_value=[old, new]):
            self.assertEqual(self.assign("spalna", "window", old["id"])[0], 200)
            body = {"room": "spalna", "kind": "window", "entity": new["id"], "previous": old["id"]}
            self.assertEqual(sensor_setup.assign(self.cfg, body, "en")[0], 200)
            self.assertEqual(sensor_setup.assign(self.cfg, body, "en")[0], 409)
        data = sensor_setup.assignments(self.cfg)
        self.assertEqual(data["window_states"][new["id"]], "on")
        room = next(r for r in data["rooms"] if r["key"] == "spalna")
        self.assertEqual(room["windows"], [new["id"]])

    def test_prioritize_moves_a_saved_sensor_to_the_front_without_enabling_live_feed(self):
        profile = profil.load()
        room = next(r for r in profile["izby"] if r["kluc"] == "spalna")
        room["ha"] = ["sensor.primary", "sensor.backup", "sensor.extra"]
        self.assertEqual(profil.save(profile), [])
        body = {"room": "spalna", "kind": "temperature", "entity": "sensor.backup", "prioritize": True}
        with patch.object(sensor_setup, "catalog", side_effect=AssertionError("Unexpected discovery")):
            self.assertEqual(sensor_setup.assign(self.cfg, body, "en")[0], 200)
            self.assertEqual(sensor_setup.assign(self.cfg, dict(body, entity="sensor.other"), "en")[0], 409)
        room = next(r for r in profil.load()["izby"] if r["kluc"] == "spalna")
        self.assertEqual(room["ha"], ["sensor.backup", "sensor.primary", "sensor.extra"])
        self.assertFalse(room.get("ha_live", False))

    def test_replace_thermometer_keeps_other_assignments(self):
        profile = profil.load()
        room = next(r for r in profile["izby"] if r["kluc"] == "spalna")
        room["ha"] = ["sensor.primary", "sensor.backup", "sensor.extra"]
        self.assertEqual(profil.save(profile), [])
        body = {"room": "spalna", "kind": "temperature", "entity": "sensor.room", "previous": "sensor.backup"}
        self.assertEqual(sensor_setup.assign(self.cfg, body, "en")[0], 200)
        room = next(r for r in profil.load()["izby"] if r["kluc"] == "spalna")
        self.assertEqual(room["ha"], ["sensor.primary", "sensor.room", "sensor.extra"])

    def test_radiator_remap_waits_for_restore(self):
        with closing(common.adb(self.cfg)) as db:
            noc_radiatory._save(db, {"active": False, "rooms": {"spalna": {"restoring": True}}})
        with patch.object(sensor_setup, "load_cfg", return_value=self.cfg),                 patch.object(sensor_setup, "save_cfg") as save:
            self.assertEqual(self.assign("spalna", "radiator", "climate.bedroom")[0], 409)
            save.assert_not_called()
            with closing(common.adb(self.cfg)) as db:
                noc_radiatory._save(db, {"active": False, "rooms": {}})
            self.assertEqual(self.assign("spalna", "radiator", "climate.bedroom")[0], 200)
            save.assert_called_once_with({"RADIATOR_SPALNA": "climate.bedroom"})

    def test_wrong_sensor_type_is_rejected(self):
        self.assertEqual(self.assign("spalna", "radiator", "sensor.room")[0], 400)


if __name__ == "__main__":
    unittest.main()
