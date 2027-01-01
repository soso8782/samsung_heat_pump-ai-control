"""HA inventory, control validation and reversible per-room schedules."""
import sqlite3
import unittest
from unittest.mock import patch

import noc_radiatory as nr
import utlm
import valves


class Valves(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.addCleanup(self.c.close)
        self.c.execute("CREATE TABLE state(k TEXT PRIMARY KEY, v TEXT)")
        self.cfg = {"DRY_RUN": "0"}
        self.entity = "climate.loft_radiator"
        self.lock = "switch.loft_child_lock"
        a = dict(temperature=24, hvac_modes=["heat","off"], min_temp=5, max_temp=30,
                 target_temp_step=.5, preset_modes=["manual","auto"])
        extras = [[self.lock,"Lock","off","",None,None,None,[]],
                  ["button.loft_reset","Reset","unknown","",None,None,None,[]]]
        raw = [[self.entity,"Valve","Loft","TRV","heat",a,extras],
               ["climate.car","Car",None,"AC","heat",a,[]]]
        with patch.object(valves.room_feed, "post", return_value=raw):
            self.devices = valves.inventory(self.cfg)
        self.assertEqual(list(self.devices), [self.entity])
        self.key = self.devices[self.entity]["key"]
        self.live = {self.entity:24, "climate.detska_radiator":23, "climate.spalna_radiator":24}
        self.modes = {}
        self.enterContext(patch.object(nr, "_read", lambda cfg,e: (self.live[e], self.modes.get(e,"heat"))))
        self.enterContext(patch.object(nr, "_write", lambda cfg,e,v: self.live.update({e:v})))

    def tick(self, active=True):
        nr.tick(self.cfg, self.c, 1800000000, active, utlm.load_cfg(self.c))

    def night(self, enabled=True, goal=20):
        valves.update(self.cfg,self.c,self.devices,dict(action="night", entity=self.entity, enabled=enabled, goal=goal))

    def test_opt_in_and_disable_while_active(self):
        self.tick()
        self.assertEqual(self.live[self.entity],24)
        self.night()
        self.tick()
        self.assertEqual(self.live[self.entity],20)
        self.night(False)
        self.tick()
        self.assertEqual(self.live[self.entity],24)
        self.assertNotIn(self.key,nr.status(self.c)["rooms"])

    def test_manual_edit_survives(self):
        self.night()
        self.tick()
        self.live[self.entity] = 22
        self.tick()
        self.tick(False)
        self.assertEqual(self.live[self.entity],22)

    def test_off_and_already_cool(self):
        self.night()
        self.modes[self.entity] = "off"
        self.tick()
        self.assertEqual(self.live[self.entity],24)
        self.modes.clear()
        self.live[self.entity] = 18
        self.tick()
        self.assertEqual(self.live[self.entity],18)

    def test_legacy_and_other_room(self):
        self.devices[self.entity]["key"]="spalna"
        self.night(False,21.5)
        self.assertEqual(utlm.load_cfg(self.c)["bedroom"],21.5)
        self.tick()
        self.assertEqual(self.live["climate.spalna_radiator"],24)
        with patch.object(valves,"get_targets",return_value={"loft":{"min":23}}), \
             patch.object(utlm,"get_targets",side_effect=lambda c:{"loft":{"min":23}}):
            for value in (20.5,None):
                valves.update(self.cfg,self.c,self.devices,dict(action="minimum",room="loft",value=value))
                self.assertEqual(utlm.night_targets(self.c)["loft"]["min"],value or 23)

    def test_allowlist(self):
        row=self.devices[self.entity]
        for field,value,path in [("temperature",21.5,"climate/set_temperature"),
                                 ("mode","heat","climate/set_hvac_mode"),
                                 ("preset","manual","climate/set_preset_mode"),
                                 (self.lock,"on","switch/turn_on")]:
            self.assertEqual(valves.service(row,field,value)[0],path)
        for field,value in [("temperature",31),("temperature",21.2),("temperature",True),
                            ("mode","cool"),("switch.other","on"),("button.loft_reset",True)]:
            with self.assertRaises(ValueError):
                valves.service(row,field,value)
        with self.assertRaises(ValueError):
            self.night(True,22.2)
        with self.assertRaises(ValueError):
            valves.update({"DRY_RUN":"1"},self.c,self.devices,
                          dict(action="control",entity=self.entity,field="mode",value="off"))


if __name__ == "__main__":
    unittest.main()
