"""Simulate ventilation against real contact/event storage, without touching live valves."""
from contextlib import closing
import unittest
from unittest.mock import patch

import common
import contacts
import noc_radiatory as nr
import utlm
import ventilation as v


class VentilationTest(unittest.TestCase):
    def setUp(self):
        self.cfg = {"AGENT_DB": ":memory:", "DRY_RUN": "0"}
        self.c = self.enterContext(closing(common.adb(self.cfg)))
        common.set_state(self.c, "mode", "control")
        self.now = 1800000000
        self.entity = "climate.detska_radiator"
        self.eid = "binary_sensor.detska_window"
        contacts.apply_items(self.c, [{"id": self.eid, "state": "on", "dc": "window"}], self.now)
        self.c.execute("UPDATE contacts SET enabled=1, group_id=(SELECT id FROM contact_groups WHERE room='detska')")
        self.c.commit()
        self.rule = dict(entity=self.entity, enabled=True, delay=5, resume=0)
        utlm._jset(self.c, v.RULE + "detska", self.rule)
        self.goal = 23
        self.writes = []
        self.enterContext(patch.object(nr, "_read", side_effect=lambda cfg, e: (self.goal, "heat")))
        self.write = self.enterContext(patch.object(nr, "_write", side_effect=self.send))
        self.night = self.enterContext(patch.object(utlm, "night_active", return_value=False))
        self.enterContext(patch.object(nr, "selected", return_value={"detska": (self.entity, 22.5)}))

    def send(self, cfg, entity, goal):
        self.assertEqual(entity, self.entity)
        self.goal = goal
        self.writes.append(goal)

    def step(self, *offsets):
        for offset in offsets:
            v.tick(self.cfg, self.c, self.now + offset)

    def close(self, offset):
        contacts.set_one(self.c, self.eid, "off", self.now + offset)
        self.step(offset)

    def test_exact_delay_and_instant_resume(self):
        self.step(0, 4.99)
        self.assertEqual(self.writes, [])
        self.step(5, 6, 8)
        self.close(9)
        self.step(10)
        self.assertEqual(self.writes, [5, 23])
        self.assertIsNone(common.get_state(self.c, v.LIVE+"detska"))

    def test_short_open(self):
        self.step(0, 4)
        self.close(5)
        self.step(6)
        self.assertEqual(self.writes, [])

    def test_manual_edit_wins(self):
        self.step(0, 5, 6)
        self.goal = 20
        self.close(7)
        self.assertEqual(self.writes, [5])

    def test_delayed_resume_and_ignore(self):
        utlm._jset(self.c, v.RULE+"detska", dict(self.rule, resume=30))
        self.step(0, 5, 6)
        self.close(7)
        self.step(36)
        self.assertEqual(self.goal, 5)
        self.step(37, 38)
        self.assertEqual(self.goal, 23)
        contacts.set_one(self.c, self.eid, "on", self.now+40)
        self.step(40, 45, 46)
        contacts.ignore_open(self.c, self.eid, self.now+40, True, self.now+47)
        self.step(47)
        self.assertEqual(self.writes, [5, 23, 5, 23])

    def test_night_begins_and_ends_while_airing(self):
        self.step(0, 5, 6)
        self.night.return_value = True
        nr.tick(self.cfg, self.c, self.now+7, True, {})
        self.close(8)
        self.step(9)
        self.assertEqual(self.writes, [5, 22.5])
        self.assertEqual(nr.status(self.c)["rooms"]["detska"]["original"], 23)
        contacts.set_one(self.c, self.eid, "on", self.now+10)
        self.step(10, 15, 16)
        self.night.return_value = False
        nr.tick(self.cfg, self.c, self.now+17, False, {})
        self.close(18)
        self.step(19)
        self.assertEqual(self.writes, [5, 22.5, 5, 23])
        self.assertFalse(nr.status(self.c)["rooms"])

    def test_pending_lowering_after_close(self):
        self.write.side_effect = lambda *args: None
        self.step(0, 5)
        self.close(6)
        self.goal = 5
        self.write.side_effect = self.send
        self.step(7, 8)
        self.assertEqual(self.writes, [23])

    def test_limits_and_dry_run(self):
        for n in [-1, True, 601, 1.5]:
            self.assertFalse(v.configure(self.cfg, self.c, dict(self.rule, room="detska", delay=n)))
        self.cfg["DRY_RUN"] = "1"
        self.step(0, 5, 10)
        self.assertEqual(self.writes, [])

    def test_two_contacts(self):
        self.step(0, 5, 6)
        self.c.execute("INSERT INTO contacts(entity_id,enabled,state,since,last_seen,group_id) "
                       "SELECT 'binary_sensor.second',enabled,state,since,last_seen,group_id FROM contacts")
        self.c.commit()
        self.close(7)
        self.assertEqual(self.goal, 5)
        contacts.set_one(self.c, "binary_sensor.second", "off", self.now+8)
        self.step(8)
        self.assertEqual(self.goal, 23)


if __name__ == "__main__":
    unittest.main()
