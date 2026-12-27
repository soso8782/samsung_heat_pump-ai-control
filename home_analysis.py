"""Read-only home telemetry for administrators. Never expose the HA state inventory."""
import json
import re
import time

import floor
import profil
import room_feed
from common import adb

ENTITY = re.compile(r"(?:sensor|binary_sensor|climate|switch|number|valve|cover|input_number|weather)\.[a-z0-9_]+")
INVENTORY = "{{ states | map(attribute='entity_id') | list | tojson }}"
VALUES = """{% set ns = namespace(rows=[]) %}
{% for s in expand(IDS) %}
{% set ns.rows = ns.rows + [[s.entity_id, s.state, s.attributes.unit_of_measurement | default('')]] %}
{% endfor %}{{ ns.rows | tojson }}"""


def sensors(cfg):
    try:
        ids = room_feed.post(cfg, "template", {"template": INVENTORY})
        return {"ok": True, "entities": sorted({e for e in ids if isinstance(e, str) and ENTITY.fullmatch(e)})}
    except (OSError, ValueError, TypeError, RuntimeError, KeyError):
        return {"ok": False, "entities": []}


def report(cfg):
    p = profil.load()
    house = p.get("house", {})
    ids = set(house.get("sensors", {}).values())
    for zone in house.get("zones", []):
        for group in ("sensors", "actuators"):
            ids.update(zone.get(group, {}).values())
    for room in p["izby"]:
        ids.update(room.get("ha") or [])
    ids = sorted(e for e in ids if ENTITY.fullmatch(e))
    states = {}
    if ids:
        try:
            rows = room_feed.post(cfg, "template", {"template": VALUES.replace("IDS", json.dumps(ids))})
            for entity, value, unit in rows:
                if entity in ids and value not in ("unknown", "unavailable", None):
                    states[entity] = {"state": value, "attributes": {"unit_of_measurement": unit}}
        except (OSError, ValueError, TypeError, RuntimeError, KeyError):
            states = {}
    c = adb(cfg)
    try:
        result = floor.report(cfg, c, int(time.time()), p, states)
    finally:
        c.close()
    result["measurements"] = [{"id": e, "value": states.get(e, {}).get("state"),
                               "unit": states.get(e, {}).get("attributes", {}).get("unit_of_measurement")} for e in ids]
    return result
