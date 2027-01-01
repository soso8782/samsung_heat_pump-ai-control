"""Regression tests for independent overnight comfort limits."""
import unittest
from unittest.mock import patch

from test_utlm import Base, ts
import app
import ha_api
import noc_voda
import utlm
from common import S


class NightMinima(Base):
    def setUp(self):
        super().setUp()
        self.start = ts(2026, 12, 31, 22)
        self.modes(night="control")
        self.enterContext(patch.object(utlm, "TARGET_ROOMS", ("spalna", "detska", "kuchyna")))
        self.enterContext(patch.object(utlm, "get_targets", lambda c: {
            "detska": {"min": 23}, "spalna": {"min": 21}, "kuchyna": {"min": 22.5}}))
        utlm.save_cfg_state(self.c, dict(utlm.load_cfg(self.c), kids_min=22, bedroom_min=21,
                                         sleep_auto=True, delta=-0.5))

    def guard(self, minute):
        return utlm.rooms_guard(self.cfg, self.c, self.start + minute * 60, 0,
                                night=True, since=self.start)

    def test_schedule(self):
        self.sample(S["detska"], self.start, 22.94)
        self.assertFalse(utlm.rooms_guard(self.cfg, self.c, self.start, 0)[0])
        self.assertTrue(utlm.rooms_guard(self.cfg, self.c, self.start, 0, night=True)[0])
        self.assertEqual(utlm.current_targets(self.c, self.start)["detska"]["min"], 22)
        self.assertEqual(utlm.current_targets(self.c, self.start + 9 * 3600)["detska"]["min"], 23)
        self.assertEqual(utlm.night_targets(self.c)["kuchyna"]["min"], 22.5)

    def test_duration_and_water(self):
        utlm._jset(self.c, noc_voda.KEY, {"applied": -1, "ts": self.start})
        for i in range(16):
            self.sample(S["spalna"], self.start + i * 60, 20.9)
            self.assertEqual(self.guard(i)[0], i < 15)
            self.assertEqual(noc_voda.comfort_ok(self.cfg, self.c, self.start + i * 60), i < 15)
        self.assertEqual(self.guard(15), (False, "spalna"))
        self.assertTrue(self.guard(17)[0])

    def test_gap_recovery_and_different_rooms(self):
        for i in range(21):
            if i != 10:
                self.sample(S["spalna"], self.start + i * 60, 20.9)
            self.sample(S["detska"], self.start + i * 60, 22 if i == 10 else 21.9)
            if i > 8:
                self.sample(S["kuchyna"], self.start + i * 60, 22.4)
        self.assertTrue(self.guard(20)[0])

    def test_ha_edit_and_reset(self):
        with patch.object(utlm, "tick"):
            for value, code in [("21,5", 200), (21.2, 400), (31, 400), (None, 200)]:
                result, body = ha_api.dispatch(self.cfg, "/api/ha/v1/night_schedule",
                                               {"kids_min": value}, app)
                self.assertEqual(result, code, body)
                self.assertEqual(utlm.night_targets(self.c)["detska"]["min"],
                                 23 if value is None else 21.5)


if __name__ == "__main__":
    unittest.main()
