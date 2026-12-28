"""Discover and assign Home Assistant devices through the heating UIs."""
from contextlib import closing
import re
from threading import Lock

import contacts
import profil
import radiatory
import room_feed
from common import S, adb, load_cfg, save_cfg
from i18n import tr

PATH = "/api/ha/v1/sensor_setup"
LOCK = Lock()
ENTITY = {
    "temperature": re.compile(r"sensor\.[a-z0-9_]+"),
    "radiator": re.compile(r"climate\.[a-z0-9_]+"),
    "window": re.compile(r"binary_sensor\.[a-z0-9_]+"),
}
TEMPLATE = """
{%- set ns = namespace(rows=[]) -%}
{%- for s in states.sensor if s.attributes.device_class == 'temperature'
    and s.attributes.unit_of_measurement in ['°C', '°F'] -%}
{%- set ns.rows = ns.rows + [['temperature', s.entity_id, s.name, area_name(s.entity_id)]] -%}
{%- endfor -%}
{%- for s in states.climate if 'heat' in s.attributes.hvac_modes | default([])
    and s.attributes.supported_features | default(0) | bitwise_and(1) -%}
{%- set ns.rows = ns.rows + [['radiator', s.entity_id, s.name, area_name(s.entity_id)]] -%}
{%- endfor -%}
{%- for s in states.binary_sensor if s.attributes.device_class in ['door','window','opening','garage_door'] -%}
{%- set ns.rows = ns.rows + [['window', s.entity_id, s.name, area_name(s.entity_id)]] -%}
{%- endfor -%}
{{ ns.rows | tojson }}
"""


def catalog(cfg):
    raw = room_feed.post(cfg, "template", {"template": TEMPLATE})
    if not isinstance(raw, list):
        raise ValueError("Invalid Home Assistant inventory")
    items = []
    for row in raw:
        if not isinstance(row, list) or len(row) != 4:
            continue
        kind, entity, name, area = row
        if isinstance(kind, str) and kind in ENTITY and isinstance(entity, str) and ENTITY[kind].fullmatch(entity):
            items.append(dict(kind=kind, id=entity, name=str(name or entity)[:200], area=str(area or "")[:100]))
    return sorted(items, key=lambda row: (row["kind"], row["area"].casefold(), row["name"].casefold(), row["id"]))


def overview(cfg, lang):
    try:
        devices = catalog(cfg)
    except (OSError, ValueError, KeyError):
        return 503, {"error": tr("srv.sensor_setup.unreachable", lang)}
    profile = profil.load()
    known = {row["id"] for row in devices if row["kind"] == "radiator"}
    rad = {room: entity for entity, room in radiatory.entities(cfg).items()
           if entity in known or cfg.get("RADIATOR_" + room.upper()) == entity}
    with closing(adb(cfg)) as db:
        groups, _ = contacts.tree(db)
    windows = {}
    for group in groups:
        if group["room"]:
            windows.setdefault(group["room"], []).extend(row["entity_id"] for row in group["sensors"] if row["enabled"])
    rooms = [dict(key=r["kluc"], name=r["nazov"], reference=r["referencna"],
                  temperature=r.get("ha", []), active=bool(r.get("ha_live")),
                  radiator=rad.get(r["kluc"], ""), windows=windows.get(r["kluc"], []))
             for r in profile["izby"]]
    return 200, {"devices": devices, "rooms": rooms, "restart_required": profil.esp_s(profile) != S}


def assign(cfg, body, lang):
    key, kind, entity = (body.get(k) for k in ("room", "kind", "entity"))
    if (not isinstance(key, str) or not isinstance(kind, str) or kind not in ENTITY
            or not isinstance(entity, str) or not ENTITY[kind].fullmatch(entity)):
        return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
    try:
        # A newly paired window may be visible before the contact poller sees it.
        items = contacts.fetch(cfg, lang=lang) if kind == "window" else []
        if kind == "window":
            exists = any(item["id"] == entity for item in items)
        else:
            exists = any(row["id"] == entity and row["kind"] == kind for row in catalog(cfg))
    except (OSError, ValueError, RuntimeError, KeyError):
        return 503, {"error": tr("srv.sensor_setup.unreachable", lang)}
    if not exists:
        return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
    with LOCK:
        profile = profil.load()
        room = next((r for r in profile["izby"] if r["kluc"] == key), None)
        if room is None:
            return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
        if kind == "temperature":
            room["ha"] = ([entity] + [e for e in room.get("ha", []) if e != entity])[:5]
            # Reference-room control requires the existing explicit live-feed opt-in.
            if not room["referencna"]:
                room["ha_live"] = True
            errs = profil.save(profile, lang=lang)
            if errs:
                return 400, {"error": errs[0]}
        elif kind == "radiator":
            import noc_radiatory
            live_cfg = load_cfg()
            mapping = radiatory.entities(live_cfg)
            existing = next((eid for eid, r in mapping.items() if r == key), None)
            if mapping.get(entity) not in (None, key):
                return 400, {"error": tr("srv.sensor_setup.duplicate", lang)}
            with closing(adb(cfg)) as db:
                night = noc_radiatory.status(db)
                if existing != entity and (night["active"] or night["rooms"].get(key)):
                    return 409, {"error": tr("srv.sensor_setup.night", lang)}
                save_cfg({"RADIATOR_" + key.upper(): entity})
        else:
            with closing(adb(cfg)) as db:
                if not db.execute("SELECT 1 FROM contacts WHERE entity_id=?", (entity,)).fetchone():
                    contacts.apply_items(db, items, lang=lang)
                groups = contacts.groups(db)
                group = next((g for g in groups if g["room"] == key), None)
                if group:
                    gid = group["id"]
                else:
                    name = room["nazov"]
                    used = {g["name"].casefold() for g in groups}
                    number = 2
                    while name.casefold() in used:
                        suffix = " " + str(number)
                        name = room["nazov"][:40-len(suffix)] + suffix
                        number += 1
                    gid = contacts.group_save(db, name, key, lang=lang)
                contacts.update_contact(db, entity, group_id=gid, enabled=True, lang=lang)
    return 200, {"ok": True, "restart_required": profil.esp_s(profile) != S,
                 "reference": kind == "temperature" and room["referencna"] and not room.get("ha_live")}
