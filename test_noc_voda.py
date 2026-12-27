"""Focused tests for the owned night offset in noc_voda."""
import os
import sys
import types
import unittest
from unittest import mock

os.environ.setdefault("DRY_RUN", "1")
import noc_voda
from common import get_state
from test_utlm import Base


class WaterOffset(Base):
    def setUp(self):
        super().setUp()
        self.live = -1.0
        self.limit = -5.0
        self.safe = False
        self.writes = []
        ag = types.SimpleNamespace(SELECT_ENT="select.mode", WATER_OFFSET="number.offset",
                                   BEZPECNY_ENT="binary_sensor.safe", E_MAXN="number.maxn")
        ag.esp_select_get = lambda cfg, ent: ("Vypnutá", [])
        ag._esp_val = lambda cfg, domain, name: self.safe if domain == "binary_sensor" else (self.limit if name == ag.E_MAXN else self.live)
        def set_offset(cfg, value):
            self.writes.append(value)
            self.live = value
        ag.set_night_offset = set_offset
        self.agent_mock = ag
        self.agent_patch = mock.patch.object(noc_voda.utlm, "_agent", lambda: ag)
        self.agent_patch.start()
        self.addCleanup(self.agent_patch.stop)
        self.comfort_patch = mock.patch.object(noc_voda, "comfort_ok", lambda cfg, c, now: True)
        self.comfort_patch.start()
        self.addCleanup(self.comfort_patch.stop)
        self.dry_patch = mock.patch.object(noc_voda, "is_dry", lambda cfg: False)
        self.dry_patch.start()
        self.addCleanup(self.dry_patch.stop)

    def test_apply_capped_at_minus_two_and_restore(self):
        self.limit = -8.0
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1000, True))
        self.assertEqual(self.writes, [-2.0])
        self.assertEqual(noc_voda.status(self.c)["base"], -1.0)
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1060, True))
        self.assertEqual(self.writes, [-2.0])
        self.assertFalse(noc_voda.tick(self.cfg, self.c, 1120, False))
        self.assertEqual(self.writes, [-2.0, -1.0])
        self.assertEqual(noc_voda.status(self.c), {})

    def test_apply_is_capped_by_firmware_minimum(self):
        self.live = 0.0
        self.limit = -0.5
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1000, True))
        self.assertEqual(self.writes, [-0.5])

    def test_manual_override_is_not_restored(self):
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1000, True))
        self.live = -1.5
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1060, True))
        self.assertEqual(noc_voda.status(self.c)["phase"], "override")
        self.assertEqual(self.writes, [-2.0])
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1120, True))
        self.assertEqual(self.writes, [-2.0])

    def test_safety_sensor_blocks_apply_and_restores_existing_offset(self):
        self.safe = True
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1000, True))
        self.assertEqual(self.writes, [])
        self.assertEqual(noc_voda.status(self.c), {})
        self.safe = False
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1060, True))
        self.assertEqual(self.writes, [-2.0])
        self.safe = True
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1120, True))
        self.assertEqual(self.writes, [-2.0])
        self.safe = False
        self.assertFalse(noc_voda.tick(self.cfg, self.c, 1180, False))
        self.assertEqual(self.writes, [-2.0, -1.0])

    def test_dry_run_does_not_write(self):
        self.dry_patch.stop()
        self.addCleanup(self.dry_patch.start)
        self.assertTrue(noc_voda.tick(self.cfg, self.c, 1000, True))
        self.assertEqual(self.writes, [])
        self.assertEqual(noc_voda.status(self.c), {})


if __name__ == "__main__":
    unittest.main()
