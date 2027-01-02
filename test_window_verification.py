"""Regression tests for the long-opening check sent to Heating."""
from contextlib import closing
from unittest import TestCase, main
from unittest.mock import patch

import common
import contacts
import notify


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
        self.db.execute("UPDATE contacts SET enabled=1, since=?", (self.now - 20 * 60,))
        self.db.commit()

    def check(self, after=0, fresh=True):
        now = self.now + after
        if fresh:
            self.db.execute("UPDATE contacts SET last_seen=?", (now,))
            self.db.commit()
        contacts.check_notifications(self.cfg, self.db, now)

    def test_ignore_until_real_close(self):
        eid = "binary_sensor.window"
        now = self.now
        self.check()
        self.assertFalse(contacts.ignore_open(self.db, eid, now, True, now))
        self.assertTrue(contacts.ignore_open(self.db, eid, now-1200, True, now+60))
        self.assertTrue(contacts.list_contacts(self.db)[0]["ignored"])
        self.assertEqual(contacts.open_now(self.db), [])
        self.assertEqual(contacts.open_minutes_total(self.db, now, now+300, now=now+300), 1)
        contacts.set_one(self.db, eid, "unavailable", now+110)
        contacts.set_one(self.db, eid, "on", now+120)
        self.check(1800)
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(contacts.open_now(self.db), [])
        contacts.set_one(self.db, eid, "off", now+1810)
        self.assertFalse(contacts.ignored(self.db, eid))
        contacts.set_one(self.db, eid, "on", now+1820)
        self.assertEqual(contacts.open_now(self.db)[0]["entity_id"], eid)
        self.check(3100)
        self.assertEqual(self.send.call_count, 2)

    def test_ha_poll_and_manual_resume(self):
        eid = "binary_sensor.window"
        now = self.now
        self.assertTrue(contacts.ignore_open(self.db, eid, now-1200, True, now))
        items = [{"id": e, "state": "on", "dc": "window"} for e in (eid, "binary_sensor.other")]
        contacts.apply_items(self.db, items, now+10)
        self.db.execute("UPDATE contacts SET enabled=1")
        self.db.commit()
        self.assertEqual([o["entity_id"] for o in contacts.open_now(self.db)], ["binary_sensor.other"])
        self.assertTrue(contacts.ignore_open(self.db, eid, now+10, False, now+20))
        self.assertEqual(len(contacts.open_now(self.db)), 2)
        self.assertTrue(contacts.ignore_open(self.db, eid, now+10, True, now+25))
        items[0]["state"] = "off"
        contacts.apply_items(self.db, items, now+30)
        self.assertFalse(contacts.ignored(self.db, eid))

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

    def test_twenty_minutes_even_if_regular_warning_is_later(self):
        common.set_state(self.db, "window_notify_min", 90)
        self.check(-60)
        self.send.assert_not_called()
        self.check()
        self.assertIn("20 min", self.send.call_args.args[2])

    def test_confirmation_mutes_only_the_opening_in_that_message(self):
        eid = "binary_sensor.window"
        self.check()
        opening = self.send.call_args.kwargs["window"]
        note = notify._store_notification(self.db, self.now, "okno", "Window", "Check", opening)
        self.assertEqual(notify.read_notification(self.db, note, "user")["window_confirmation"], "available")
        self.assertTrue(notify.confirm_window(self.db, note, "user"))
        self.assertTrue(notify.confirm_window(self.db, note, "user"))
        self.assertEqual(notify.read_notification(self.db, note, "user")["window_confirmation"], "confirmed")
        common.set_state(self.db, "window_repeat_min", 1)
        self.check(1800)
        self.assertEqual(self.send.call_count, 1)
        self.assertEqual(contacts.open_now(self.db, self.now + 1800)[0]["entity_id"], eid)
        old_note = notify._store_notification(self.db, self.now, "okno", "Old", "Check", (eid, self.now - 3600))
        self.assertFalse(notify.confirm_window(self.db, old_note, "user"))
        self.db.execute("UPDATE contacts SET since=?", (self.now + 1800,))
        self.db.commit()
        self.check(3000)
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
