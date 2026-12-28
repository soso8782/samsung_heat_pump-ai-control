from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import common
import utlm
import vacation


class VacationTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(TemporaryDirectory())
        self.cfg = {"AGENT_DB": str(Path(directory) / "agent.db")}
        self.db = self.enterContext(closing(common.adb(self.cfg)))
        self.now = 1800000000
        self.enterContext(patch.object(vacation.time, "time", return_value=self.now))
        self.enterContext(patch.object(utlm, "_target_sample", return_value=23.0))
        self.enterContext(patch.object(utlm, "learn_rate", return_value={"rate": .6, "fallback": False}))
        self.enterContext(patch.object(utlm, "mode", return_value="off"))
        fake = self.enterContext(patch.object(utlm, "_agent"))
        fake.return_value.room_target_current.return_value = 23.0
        fake.return_value.ROOM_TARGET_MIN = 20.0
        self.enterContext(patch.object(vacation.dhw, "TUV_ON", True))
        self.enterContext(patch.object(vacation.profil, "room_target_range", return_value=(20, 26)))

    def test_existing_away_preference_off_does_not_disable_vacation(self):
        with patch.object(vacation, "water_estimate", return_value={"minutes": 60}):
            self.assertEqual(vacation.handle(self.cfg, {"action": "save", "days": 3,
                                                       "target": 20, "dhw_target": 48})[0], 200)
            status, state = vacation.handle(self.cfg, {"action": "start"})
            self.assertEqual(status, 200)
            active = state["active"]
            self.assertEqual(active["home_minutes"], 300)
            self.assertEqual(active["water_minutes"], 60)
            self.assertTrue(vacation.pause_dhw(self.db, self.now))
            self.assertFalse(vacation.pause_dhw(self.db, active["water_start"]))
            self.assertEqual(utlm.plan(self.cfg, self.db, self.now, base=23)["target"], 20)
            self.assertEqual(utlm.plan(self.cfg, self.db, active["home_start"], base=23)["state"], "ramp")
            self.assertEqual(vacation.handle(self.cfg, {"action": "start"})[1]["active"]["since"], active["since"])
            vacation.handle(self.cfg, {"action": "cancel"})
            self.assertFalse(vacation.pause_dhw(self.db, self.now))

    def test_unsafe_or_missing_plan_does_not_start(self):
        self.assertEqual(vacation.handle(self.cfg, {"action": "start"})[0], 409)
        self.assertEqual(vacation.handle(self.cfg, {"action": "save", "target": 12})[0], 400)
        self.assertIsNone(vacation.active_plan(self.db, self.now))

    def test_recovery_boost_is_single_and_guarded(self):
        utlm._jset(self.db, "utlm_away", {"src": "vacation", "since": self.now-7200,
                                        "until": self.now+1200, "dhw_target": 48})
        with (patch.object(vacation, "water_estimate", return_value={"minutes": 30}),
              patch.object(vacation.dhw, "can_start", return_value=(False, "")) as guard,
              patch.object(vacation.dhw, "manual_start", return_value=(True, "")) as boost):
            vacation.prepare_dhw(self.cfg, self.db, self.now)
            boost.assert_not_called()
            guard.return_value = (True, "")
            vacation.prepare_dhw(self.cfg, self.db, self.now)
            vacation.prepare_dhw(self.cfg, self.db, self.now)
            self.assertEqual(boost.call_count, 1)


if __name__ == "__main__":
    unittest.main()
