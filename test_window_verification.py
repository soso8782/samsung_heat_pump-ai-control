"""Regression tests for the long-opening check sent to Heating."""
from contextlib import closing
from unittest import TestCase, main
from unittest.mock import patch

import common
import contacts


class WindowVerification(TestCase):
    def setUp(self):
        self.now = 1800000000
        self.db = self.enterContext(closing(common.adb({"AGENT_DB": ":memory:"})))
        self.cfg = {"UI_LANG": "sk"}
        self.enterContext(patch.object(contacts, "_outside_temp", return_value=None))
        self.send = self.enterContext(patch.object(contacts, "_send", return_value=True))
        common.set_state(self.db, "window_repeat_min", 0)
        contacts.apply_items(self.db, [{"id": "binary_sensor.window", "name": "Window",
                                        "dc": "window", "state": "on"}], self.now)
        self.db.execute("UPDATE contacts SET enabled=1, since=?", (self.now - 3600,))
        self.db.commit()

    def check(self, after=0, fresh=True):
        now = self.now + after
        if fresh:
            self.db.execute("UPDATE contacts SET last_seen=?", (now,))
            self.db.commit()
        contacts.check_notifications(self.cfg, self.db, now)

    def test_sends_once_even_with_regular_reminders_disabled(self):
        self.check()
        self.assertIn("Je naozaj otvorené?", self.send.call_args.args[2])
        self.assertIn("batériu", self.send.call_args.args[2])
        self.check(3600)
        self.assertEqual(self.send.call_count, 1)
        self.db.execute("UPDATE contacts SET since=?", (self.now + 3600,))
        self.db.commit()
        self.check(7200)
        self.assertEqual(self.send.call_count, 2)

    def test_waits_for_recent_state(self):
        self.check(300, fresh=False)
        self.assertNotIn("Je naozaj otvorené?", self.send.call_args.args[2])
        self.check(320)
        self.assertIn("Je naozaj otvorené?", self.send.call_args.args[2])

    def test_failed_attempt_retries_after_backoff(self):
        self.send.side_effect = [False, True]
        self.check()
        self.check(60)
        self.assertEqual(self.send.call_count, 1)
        self.check(300)
        self.assertIn("Je naozaj otvorené?", self.send.call_args.args[2])
        self.assertEqual(self.send.call_count, 2)


if __name__ == "__main__":
    main()
