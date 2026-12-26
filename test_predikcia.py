import json
import sqlite3
import unittest
from unittest.mock import Mock, patch

import predikcia as p
from common import get_state, set_state


class Prediction(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.addCleanup(self.c.close)
        self.c.execute("CREATE TABLE state(k TEXT PRIMARY KEY, v TEXT)")
        self.now = 1800000000
        clock = patch.object(p.time, "time", return_value=self.now)
        clock.start()
        self.addCleanup(clock.stop)
        self.ag = Mock(ROOM_TARGET_MIN=17, ROOM_TARGET_MAX=26, ROOM_TARGET_ENT="goal", E_CHYBA="error")
        self.ag.num = float
        self.goal = 22
        self.ag._esp_val.side_effect = lambda cfg, domain, name: {"binary_sensor":False, "number":self.goal, "sensor":0}[domain]
        self.cfg = {}
        self.rows = [dict(ts=self.now-(96-i)*3600, n=60, vonku=5+i%4, ciel=22,
                          kwh=0.5+(i%3)*0.1, cop=3, tuv_min=0, odmraz_min=0,
                          beh_min=50, kurenie_min=50, **{p.REF_ROOM: 21.6}) for i in range(96)]
        self.plan = dict(status="ok", target=22, hours=[dict(room=21.6, kw=1)], mae=0.12)
        for obj, name, value in [(p, "rows_for", self.rows), (p.plan_dom,"plan",self.plan),
                                 (p.optimizer,"_fit",[0,0.96,0.04,0.05]), (p,"tcq",[(21.6,)]),
                                 (p.contacts,"open_now",[])]:
            m = patch.object(obj, name, return_value=value)
            m.start()
            self.addCleanup(m.stop)
        self.mode("control")

    def mode(self, mode):
        set_state(self.c,"mode",mode)
        set_state(self.c,"prediction_auto","1")

    def tick(self, dt=0):
        p.tick(self.cfg, self.c, self.now+dt, self.ag)
        return p.events(self.c)[0]

    def test_preview_never_applies(self):
        self.assertEqual(p.preview(self.cfg,self.c,self.ag)["result"], "preview")
        self.ag.set_room_target.assert_not_called()
        self.assertFalse(p.events(self.c))

    def test_advice_learns_without_writes(self):
        self.mode("advise")
        self.assertEqual(self.tick()["result"],"preview")
        self.tick(60)
        self.assertEqual(len(p.events(self.c)),1)
        self.assertEqual(json.loads(get_state(self.c,"prediction_fit"))["samples"],95)
        self.ag.set_room_target.assert_not_called()

    def test_missing_fault_signal_prevents_control(self):
        self.ag._esp_val.return_value = None
        self.ag._esp_val.side_effect = None
        self.ag.num = lambda x: x
        event = self.tick()
        self.assertEqual(event["result"], "fault")
        self.assertEqual(event["delta"], 0.5)
        self.ag.set_room_target.assert_not_called()

    def test_auto_and_expiry(self):
        self.assertEqual(self.tick()["result"],"applied")
        self.assertEqual(self.ag.set_room_target.call_args.args[2],22.5)
        self.goal=22.5
        self.tick(120)
        self.ag.set_room_target.assert_called_once()
        self.assertEqual(self.tick(3600)["result"],"restored")
        self.assertEqual(self.ag.set_room_target.call_args.args[2],22)

    def test_manual_override(self):
        self.tick()
        self.goal=23
        set_state(self.c,"prediction_auto","0")
        self.assertEqual(self.tick(60)["result"],"manual")
        self.ag.set_room_target.assert_called_once()

    def test_blocked_and_dry(self):
        self.cfg["DRY_RUN"]="1"
        self.assertEqual(self.tick()["result"],"preview")
        self.cfg.clear()
        self.plan["mae"]=0.7
        self.assertEqual(self.tick(4500)["result"],"blocked")
        self.ag.set_room_target.assert_not_called()

    def test_hold_and_no_data(self):
        self.plan["hours"][0]["room"]=22
        self.assertEqual(self.tick()["result"],"hold")
        self.rows.clear()
        self.assertEqual(self.tick(4500)["result"],"history")
        self.ag.set_room_target.assert_not_called()


if __name__ == "__main__":
    unittest.main()
