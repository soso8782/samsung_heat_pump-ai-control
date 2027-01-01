"""Switch the automatic schedule mid-night without touching unowned controls."""
from unittest import main
from unittest.mock import patch

import agent
import app
import ha_api
import noc_radiatory
import noc_voda
import utlm
import valves
from test_utlm import Base, ts


class Scope(Base):
    def setUp(self):
        super().setUp()
        self.modes(night="control")
        self.cfg["DRY_RUN"] = "0"
        self.now = ts(2026, 12, 27, 23)
        self.schedule = dict(utlm.load_cfg(self.c), sleep_auto=True, delta=-.5)
        utlm.save_cfg_state(self.c, self.schedule)
        self.rooms = {"climate.spalna_radiator": 30, "climate.detska_radiator": 25}
        self.enterContext(patch.object(noc_radiatory, "_read", lambda cfg, e: (self.rooms[e], "heat")))
        self.enterContext(patch.object(noc_radiatory, "_write", lambda cfg, e, v: self.rooms.update({e:v})))
        self.mode = self.enterContext(patch.object(agent, "esp_select_get", return_value=("Posun krivky", [])))

    def switch(self, scope):
        utlm.save_cfg_state(self.c, dict(self.schedule, night_scope=scope))
        self.now += 60
        utlm.tick(self.cfg, self.c, self.now)

    def test_midnight(self):
        self.assertEqual(self.schedule["night_scope"], "combined")
        self.switch("combined")
        self.assertEqual((self.cur, list(self.rooms.values())), (22.5, [22,23]))
        self.switch("valves")
        self.assertEqual((self.cur, list(self.rooms.values())), (23, [22,23]))
        self.assertIsNone(utlm.load_run(self.c))
        self.assertEqual(utlm.plan(self.cfg,self.c,self.now)["depth"],0)
        self.switch("house")
        self.assertEqual((self.cur, list(self.rooms.values())), (22.5, [30,25]))
        utlm.tick(self.cfg,self.c,ts(2026,12,28,8))
        self.assertEqual(self.cur,23)

    def test_manual_override(self):
        self.switch("combined")
        self.cur = 24
        self.switch("valves")
        self.assertEqual(self.cur,24)
        self.assertIsNone(utlm.load_run(self.c))

    def test_water_offset(self):
        self.mode.return_value=("Vypnutá", [])
        water=[0]
        def esp(cfg, domain, name):
            if domain == "binary_sensor":
                return False
            return -5 if name == agent.E_MAXN else water[-1]
        with patch.object(agent,"_esp_val",side_effect=esp), patch.object(
                agent,"set_night_offset",side_effect=lambda cfg,v:water.append(v)), patch.object(
                noc_voda,"comfort_ok",return_value=True):
            self.switch("valves")
            self.mode.assert_not_called()
            self.switch("house")
            self.assertEqual(water,[0,-1])
            self.switch("valves")
            self.switch("valves")
            self.assertEqual(water,[0,-1,0])
            self.assertFalse(self.writes)

    def test_api(self):
        with patch.object(utlm,"tick"):
            for value in ("bad", None, True, []):
                self.assertEqual(valves.handle(self.cfg,dict(action="scope",value=value))[0],400)
            self.assertEqual(valves.handle(self.cfg,dict(action="scope",value="house"))[0],200)
            self.assertEqual(utlm.load_cfg(self.c)["night_scope"],"house")
            status, data = ha_api.dispatch(self.cfg,"/api/ha/v1/night_schedule",{"night_scope":"valves"},app)
            self.assertEqual(status,200)
            self.assertEqual(ha_api.night_schedule(data["utlm"])["night_scope"],"valves")


if __name__ == "__main__":
    main()
