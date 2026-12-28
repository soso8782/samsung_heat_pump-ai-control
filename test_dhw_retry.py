"""Focused tests for DHW writes that need another watchdog attempt."""
import unittest
from unittest import mock

import dhw
import vacation


class RetryTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(vacation, "pause_dhw", return_value=False))
        self.state = {"dhw_base": "45", "dhw_boost_value": "47", "dhw_boosted": "1"}
        self.cfg = {"DRY_RUN": "0", "UI_LANG": "sk"}
        self.get = mock.patch.object(dhw, "get_state", side_effect=lambda c, k, default="": self.state.get(k, default))
        self.set = mock.patch.object(dhw, "set_state", side_effect=lambda c, k, v: self.state.__setitem__(k, str(v)))
        self.get.start(); self.set.start()
        self.addCleanup(self.get.stop); self.addCleanup(self.set.stop)
        log_patch = mock.patch.object(dhw, "_log_action")
        log_patch.start()
        self.addCleanup(log_patch.stop)

    def test_restore_unconfirmed_remains_pending_and_boosted(self):
        with mock.patch.object(dhw, "is_dry", return_value=False), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 47})), \
             mock.patch.object(dhw, "_write_target", return_value=False):
            dhw.restore(self.cfg, None, "koniec okna")
        self.assertEqual(self.state["dhw_pending"], "restore")
        self.assertEqual(self.state["dhw_boosted"], "1")

    def test_restore_preserves_manual_target(self):
        with mock.patch.object(dhw, "is_dry", return_value=False), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 49})), \
             mock.patch.object(dhw, "_write_target") as write:
            dhw.restore(self.cfg, None, "koniec okna")
        write.assert_not_called()
        self.assertEqual(self.state["dhw_boosted"], "0")
        self.assertEqual(self.state["dhw_pending"], "")

    def test_boost_exception_remains_retryable_without_done_marker(self):
        w = {"date": "2026-12-26", "start": "12:00", "end": "14:00"}
        with mock.patch.object(dhw, "can_start", return_value=(True, "")), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 45})), \
             mock.patch.object(dhw, "_write_target", side_effect=OSError("offline")):
            dhw.start_boost(self.cfg, None, w)
        self.assertEqual(self.state["dhw_pending"], "boost")
        self.assertEqual(self.state["dhw_boosted"], "1")
        self.assertNotIn("dhw_done", self.state)

    def test_pending_boost_does_not_overwrite_base_and_marks_window_done(self):
        self.state.update(dhw_pending="boost", dhw_boosted="1")
        w = {"date": "2026-12-26", "start": "12:00", "end": "14:00"}
        c = mock.Mock()
        with mock.patch.object(dhw, "ensure_window", return_value=w), \
             mock.patch.object(dhw, "enabled", return_value=True), \
             mock.patch.object(dhw, "in_window", return_value=True), \
             mock.patch.object(dhw, "is_dry", return_value=False), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 45})), \
             mock.patch.object(dhw, "_write_target") as write:
            dhw.tick(self.cfg, c, 1798286400)
        write.assert_not_called()
        self.assertEqual(self.state["dhw_boosted"], "0")
        self.assertEqual(self.state["dhw_done"], "2026-12-26 12:00")
        self.assertEqual(self.state["dhw_pending"], "")

    def test_missing_readback_keeps_pending_until_reconnected(self):
        self.state.update(dhw_pending="boost", dhw_boosted="1")
        w = {"date": "2026-12-26", "start": "12:00", "end": "14:00"}
        esp = mock.Mock()
        esp.esp_get.side_effect = [{}, {"value": 47}]
        with mock.patch.object(dhw, "ensure_window", return_value=w), mock.patch.object(
                dhw, "enabled", return_value=True), mock.patch.object(
                dhw, "in_window", return_value=True), mock.patch.object(
                dhw, "_agent", return_value=esp), mock.patch.object(dhw, "_write_target") as write:
            dhw.tick(self.cfg, None, 100)
            self.assertEqual(self.state["dhw_pending"], "boost")
            dhw.tick(self.cfg, None, 160)
            self.assertEqual(self.state["dhw_pending"], "")
            self.assertEqual(self.state["dhw_boosted"], "1")
            write.assert_not_called()

    def test_manual_exception_keeps_operation_retryable(self):
        self.state.clear()
        with mock.patch.object(dhw, "can_start", return_value=(True, "")), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 45})), \
             mock.patch.object(dhw, "_write_target", side_effect=OSError("offline")):
            ok, _ = dhw.manual_start(self.cfg, None, 47, "user", now=100000)
        self.assertFalse(ok)
        self.assertEqual(self.state["dhw_boosted"], "1")
        self.assertEqual(self.state["dhw_pending"], "manual")

    def test_manual_timeout_clears_timer_even_when_restore_is_pending(self):
        self.state.update(dhw_pending="manual", dhw_boosted="1", dhw_manual_until="99")
        with mock.patch.object(dhw, "ensure_window", return_value=None), \
             mock.patch.object(dhw, "enabled", return_value=False), \
             mock.patch.object(dhw, "in_window", return_value=False), \
             mock.patch.object(dhw, "is_dry", return_value=False), \
             mock.patch.object(dhw, "_agent", return_value=mock.Mock(esp_get=lambda *a: {"value": 47})), \
             mock.patch.object(dhw, "_write_target", return_value=False):
            dhw.tick(self.cfg, None, 100)
        self.assertEqual(self.state["dhw_pending"], "restore")
        self.assertEqual(self.state["dhw_manual_until"], "")


if __name__ == "__main__":
    unittest.main()
