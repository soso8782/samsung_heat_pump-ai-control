"""Regression coverage for opening the exact message from a push."""
from contextlib import closing
import sqlite3
import unittest
from unittest.mock import patch

import notify


class NotificationDetailTest(unittest.TestCase):
    def test_delivery_links_to_committed_full_report(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE notify_log(id INTEGER PRIMARY KEY, ts INTEGER, "
                       "kind TEXT, title TEXT, message TEXT, ok INTEGER, error TEXT)")
            report = "Summary\n" + ("Detail\n" * 280) + "Recommendation"
            ids = []

            def deliver(cfg, conn, targets, payload, **kwargs):
                prefix = "/?notification="
                self.assertTrue(payload["url"].startswith(prefix))
                notification_id = int(payload["url"][len(prefix):])
                ids.append(notification_id)
                self.assertFalse(conn.in_transaction)
                self.assertEqual(payload["body"], "Summary")
                self.assertEqual(notify.read_notification(conn, notification_id, "admin")["message"], report)
                self.assertIsNone(notify.read_notification(conn, notification_id, "user"))
                return 1, []

            with (patch.object(notify, "adb", return_value=_ConnectionLifetime(db)),
                  patch.object(notify, "webpush", object()),
                  patch.object(notify, "push_targets", return_value=[{}]),
                  patch.object(notify, "badge_value", return_value=None),
                  patch.object(notify, "is_dry", return_value=False),
                  patch.object(notify, "push_deliver", side_effect=deliver)):
                for _ in range(2):
                    self.assertEqual(notify.send({}, "Weekly", "Summary", "tyzden", detail=report), (True, None))
            self.assertEqual(len(set(ids)), 2)
            self.assertEqual(db.execute("SELECT COUNT(*) FROM notify_log WHERE ok=1").fetchone()[0], 2)


class _ConnectionLifetime:
    def __init__(self, connection):
        self.connection = connection

    def close(self):
        pass

    def __getattr__(self, name):
        return getattr(self.connection, name)


if __name__ == "__main__":
    unittest.main()
