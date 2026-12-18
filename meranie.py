"""Optional dedicated pump power meter and local weather instruments in Home Assistant."""
import datetime
import json
import math
import re
import time
import urllib.request

# Internal names do not overlap with the whole-house electricity counter.
POWER = "TČ • HA (W)"
WIND = "Vietor • HA (m/s)"
SUN = "Žiarenie • HA (W/m²)"
SENSORS = {
    "PUMP_METER_ENTITY": (POWER, {"W": 1, "kW": 1000}, 50000),
    "WIND_ENTITY": (WIND, {"m/s": 1, "km/h": 1/3.6}, 100),
    "SOLAR_ENTITY": (SUN, {"W/m²": 1, "W/m2": 1, "kW/m²": 1000}, 1800),
}


def valid_id(name):
    return isinstance(name, str) and re.fullmatch(r"sensor\.[a-z0-9_]{1,160}", name) is not None


def parse(obj, key, now):
    _, units, maximum = SENSORS[key]
    stamp = obj.get("last_reported") or obj["last_updated"]
    when = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    if not when.tzinfo or not 0 <= now - when.timestamp() < (180 if key == "PUMP_METER_ENTITY" else 900):
        return None
    factor = units[obj["attributes"]["unit_of_measurement"]]
    v = float(obj["state"]) * factor
    return (v, int(when.timestamp())) if math.isfinite(v) and 0 <= v <= maximum else None


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def poll(cfg):
    """Only send credentials to configured HA. Never follow a redirect with the bearer header."""
    opener = urllib.request.build_opener(Direct)
    for key, (name, _, _) in SENSORS.items():
        entity = cfg.get(key, "")
        if not (valid_id(entity) and cfg.get("HA_URL") and cfg.get("HA_TOKEN")):
            continue
        try:
            url = cfg["HA_URL"].rstrip("/") + "/api/states/" + entity
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + cfg["HA_TOKEN"]})
            with opener.open(req, timeout=4) as resp:
                data = json.loads(resp.read(262144))
            value = parse(data, key, time.time()) if data["entity_id"] == entity else None
        except (ValueError, KeyError, TypeError, OSError, AttributeError, OverflowError):
            value = None
        yield name, value
