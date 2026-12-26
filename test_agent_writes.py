import sqlite3
import unittest
from unittest.mock import patch

import agent


class AgentWriteTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {"ESP_URL": "http://esp", "DRY_RUN": "1", "LANG": "sk"}

    def _conn(self):
        c = sqlite3.connect(":memory:")
        c.execute("CREATE TABLE actions(ts, entity, applied, undone, reason)")
        return c

    def test_curve_raise_fails_closed_when_season_lookup_fails(self):
        name = agent.CURVE_ENTITIES[0]
        old = agent.ALLOWED[name][0] + 1
        with patch.object(agent.interventions, "has_pending_ventil", return_value=False), \
             patch.object(agent.contacts, "season", side_effect=RuntimeError("db unavailable")) as season_lookup:
            c = self._conn()
            new, note = agent.check_action(c, {"entita": name, "hodnota": old + 1},
                                           {name: old}, 100000)
            c.close()
        season_lookup.assert_called_once()
        self.assertIsNone(new)
        self.assertTrue(note)

    def test_curve_raise_fails_closed_when_window_lookup_fails(self):
        name = agent.CURVE_ENTITIES[0]
        old = agent.ALLOWED[name][0] + 1
        with patch.object(agent.interventions, "has_pending_ventil", return_value=False), \
             patch.object(agent.contacts, "season", return_value="zima"), \
             patch.object(agent.contacts, "open_minutes_sensor", side_effect=RuntimeError("ha unavailable")) as windows:
            c = self._conn()
            new, note = agent.check_action(c, {"entita": name, "hodnota": old + 2},
                                           {name: old}, 100000)
            c.close()
        windows.assert_called_once()
        self.assertIsNone(new)
        self.assertTrue(note)

    def test_readback_retries_transient_error(self):
        responses = [OSError("temporary"), {"value": "20"}]
        with patch.object(agent, "esp_get", side_effect=responses) as get, patch.object(agent.time, "sleep"):
            ok, value, error = agent.readback_number(self.cfg, "setting", 20)
        self.assertTrue(ok)
        self.assertEqual(value, 20)
        self.assertIsNone(error)
        self.assertEqual(get.call_count, 2)

    def test_readback_reports_pending_when_all_reads_fail(self):
        with patch.object(agent, "esp_get", side_effect=OSError("offline")), patch.object(agent.time, "sleep"):
            ok, value, error = agent.readback_number(self.cfg, "setting", 20)
        self.assertFalse(ok)
        self.assertIsNone(value)
        self.assertIsInstance(error, OSError)

    def test_dry_run_undo_is_rejected(self):
        ok, message = agent.undo(self.cfg, sqlite3.connect(":memory:"), 1)
        self.assertFalse(ok)
        self.assertTrue(message)


if __name__ == "__main__":
    unittest.main()
