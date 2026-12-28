"""A full scheduled night, using a local database and fake HA and ESP devices."""
import json
from unittest import main
from unittest.mock import patch
import agent
import noc_radiatory
import noc_voda
import utlm
from common import set_state
from test_utlm import Base, ts


class NightIntegration(Base):
    def test_valve_and_target_use_only_recent_observation(self):
        now = ts(2026, 12, 27, 21, 59)
        set_state(self.c, "rad_live", json.dumps({
            "ts": now - 60, "rooms": {
                "spalna": {"goal": 22.5, "valve": 0},
                "detska": {"goal": 22.5, "valve": None},
            }
        }))
        valve = utlm.status_block(self.cfg, self.c, now)["radiators"]["observed"]
        self.assertEqual(valve["spalna"], {"goal": 22.5, "valve": 0})
        self.assertIsNone(valve["detska"]["valve"])
        self.assertEqual(utlm.status_block(self.cfg, self.c, now + 600)["radiators"]["observed"], {})

    def test_generic_writer_cannot_set_water_offset(self):
        with self.assertRaises(ValueError):
            agent.esp_set_number(self.cfg, agent.WATER_OFFSET, "-1")

    def test_weekend_no_preheat(self):
        self.modes(night="control")
        u = dict(utlm.load_cfg(self.c), sleep_auto=True, start="21:30", start_we="22:30", wake="05:30", wake_we="06:00")
        utlm.save_cfg_state(self.c, u)
        for day, hour, minute, night in [(25, 21, 30, True), (26, 5, 59, True), (26, 6, 0, False),
                                         (26, 22, 29, False), (26, 22, 30, True), (28, 5, 30, False)]:
            now = ts(2026, 12, day, hour, minute)
            self.assertEqual(utlm.plan(self.cfg, self.c, now)["state"], "night" if night else "normal")

    def test_sunday_to_monday_restart_and_manual_change(self):
        self.cfg["DRY_RUN"] = "0"
        self.modes(night="control")
        set_state(self.c, "mode", "advise")
        u = dict(utlm.load_cfg(self.c), sleep_auto=True, delta=-0.5, wake="05:30", wake_we="06:00")
        utlm.save_cfg_state(self.c, u)
        rooms = {"climate.spalna_radiator": 30, "climate.detska_radiator": 30}
        water = [-1.0]
        def esp(cfg, domain, name):
            if domain == "binary_sensor":
                return False
            return -5 if name == agent.E_MAXN else water[-1]
        with patch.object(agent, "esp_select_get", return_value=("Vypnutá", [])), \
                patch.object(agent, "_esp_val", side_effect=esp), \
                patch.object(agent, "set_night_offset", side_effect=lambda cfg, value: water.append(value)), \
                patch.object(noc_voda, "comfort_ok", return_value=True), \
                patch.object(noc_radiatory, "_read", side_effect=lambda cfg, e: (rooms[e], "heat")), \
                patch.object(noc_radiatory, "_write", side_effect=lambda cfg, e, v: rooms.update({e: v})):
            for hour, minute in [(21, 59), (22, 0), (22, 1)]:
                utlm.tick(self.cfg, self.c, ts(2026, 12, 27, hour, minute))
            self.assertEqual(list(rooms.values()), [22, 23])
            self.assertEqual(water, [-1, -2])
            self.c.close()
            from common import adb
            self.c = adb(self.cfg)
            rooms["climate.spalna_radiator"] = 21
            utlm.tick(self.cfg, self.c, ts(2026, 12, 28, 5, 29))
            self.assertEqual(water, [-1, -2])
            utlm.tick(self.cfg, self.c, ts(2026, 12, 28, 5, 30))
            self.assertEqual(list(rooms.values()), [21, 30])
            self.assertEqual(water, [-1, -2, -1])
            self.assertEqual(self.writes, [])


if __name__ == "__main__":
    main()
