import sys
import types
import unittest
from unittest import mock

import utlm
from common import set_state
from test_utlm import Base, SUN, ts


class SleepWindow(Base):
    def test_defaults_and_window_boundaries(self):
        u = utlm.load_cfg(self.c)
        self.assertFalse(u["sleep_auto"])
        self.assertEqual((u["start_we"], u["bedroom"], u["kids"]), ("22:00", 22.0, 23.0))
        self.assertFalse(utlm.sleep_window(u, ts(2026, 11, 22, 21, 59)))
        self.assertTrue(utlm.sleep_window(u, ts(2026, 11, 22, 22)))
        self.assertTrue(utlm.sleep_window(u, ts(2026, 11, 23, 6, 29)))
        self.assertFalse(utlm.sleep_window(u, ts(2026, 11, 23, 6, 30)))

    def test_evening_day_and_morning_day_controls(self):
        u = utlm.load_cfg(self.c)
        u.update(start="21:00", start_we="23:00", wake="06:00", wake_we="08:00")
        self.assertFalse(utlm.sleep_window(u, ts(2026, 11, 22, 22, 30)))
        self.assertTrue(utlm.sleep_window(u, ts(2026, 11, 22, 23)))
        self.assertTrue(utlm.sleep_window(u, ts(2026, 11, 23, 5, 59)))
        self.assertFalse(utlm.sleep_window(u, ts(2026, 11, 23, 6)))

    def test_validation(self):
        cur = utlm.load_cfg(self.c)
        err, new = utlm.validate_cfg({"sleep_auto": True, "start_we": "23:00", "bedroom": "21.5", "kids": 24}, cur)
        self.assertIsNone(err)
        self.assertEqual((new["sleep_auto"], new["start_we"], new["bedroom"], new["kids"]), (True, "23:00", 21.5, 24.0))
        for field, value in (("sleep_auto", "true"), ("start_we", "25:00"), ("bedroom", 14), ("kids", 23.2)):
            self.assertIsNotNone(utlm.validate_cfg({field: value}, cur)[0])

    def test_control_uses_delta_immediately_and_restores_at_wake(self):
        self.modes(night="control")
        set_state(self.c, "utlm_cfg", '{"sleep_auto":true,"delta":-1,"start":"22:00"}')
        radiator = types.SimpleNamespace(tick=mock.Mock(), status=lambda c: {"active": True})
        water = types.SimpleNamespace(tick=mock.Mock(return_value=False), status=lambda c: {})
        with mock.patch.dict(sys.modules, {"noc_radiatory": radiator, "noc_voda": water}), mock.patch.object(utlm, "is_dry", lambda cfg: False), self.rate(0.1):
            self.assertEqual(utlm.tick(self.cfg, self.c, ts(*SUN, 22)), "útlm")
            self.assertEqual(self.writes, [(22.0, "utlm")])
            self.assertEqual(radiator.tick.call_args.args[3], True)
            self.assertEqual(utlm.tick(self.cfg, self.c, ts(2026, 11, 23, 6, 30)), "návrat")
            self.assertEqual(self.writes[-1], (23.0, "utlm"))
            self.assertEqual(radiator.tick.call_args.args[3], False)

    def test_status_reports_exact_sleep_wake_without_ramp(self):
        self.modes(night="control")
        set_state(self.c, "utlm_cfg", '{"sleep_auto":true,"delta":-1}')
        now = ts(*SUN, 23)
        status = utlm.status_block(self.cfg, self.c, now)
        wake = ts(2026, 11, 23, 6, 30)
        self.assertEqual((status["state"], status["wake"], status["next_change"], status["next_state"]),
                         ("night", wake, wake, "normal"))
        self.assertIsNone(status["ramp_start"])
        self.assertIsNone(status["lead_h"])
        self.assertFalse(status["reduced"])

    def test_radiatory_always_ticked_in_inactive_state(self):
        radiator = types.SimpleNamespace(tick=mock.Mock(), status=lambda c: {})
        with mock.patch.dict(sys.modules, {"noc_radiatory": radiator}):
            utlm.tick(self.cfg, self.c, ts(*SUN, 23))
        radiator.tick.assert_called_once()
        self.assertFalse(radiator.tick.call_args.args[3])


if __name__ == "__main__":
    unittest.main()
