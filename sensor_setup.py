"""Discover and assign Home Assistant devices through the heating UIs."""
from contextlib import closing
import re
from threading import Lock

import contacts
import profil
import radiatory
import ventilation as airing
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
    return 200, dict(assignments(cfg), devices=devices)


def ventilation(rows):
    return [{k: d[k] for k in ("entity_id", "label", "state", "since", "ignored", "open_min")}
            for d in rows if d["enabled"] and (d["state"] == "on" or d["ignored"])]


def assignments(cfg):
    profile = profil.load()
    rad = {room: entity for entity, room in radiatory.entities(cfg).items()}
    with closing(adb(cfg)) as db:
        groups, ungrouped = contacts.tree(db)
    windows = {}
    window_states = {}
    for group in groups:
        if group["room"]:
            for row in group["sensors"]:
                if row["enabled"]:
                    windows.setdefault(group["room"], []).append(row["entity_id"])
                    window_states[row["entity_id"]] = row["state"]
    rooms = [dict(key=r["kluc"], name=r["nazov"], reference=r["referencna"],
                  temperature=r.get("ha", []), active=bool(r.get("ha_live")),
                  radiator=rad.get(r["kluc"], ""), radiator_configured=bool(cfg.get("RADIATOR_" + r["kluc"].upper())),
                  windows=windows.get(r["kluc"], []))
             for r in profile["izby"]]
    with closing(adb(cfg)) as db:
        for room in rooms:
            room["airing"] = airing.settings(db, room["key"], room["radiator"])
    active = ventilation(ungrouped + [d for g in groups for d in g["sensors"]])
    return {"rooms": rooms, "window_states": window_states, "ventilation": active,
            "can_replace": True, "can_prioritize": True, "restart_required": profil.esp_s(profile) != S}


def assign(cfg, body, lang):
    if body.get("action") == "vent_settings":
        with closing(adb(cfg)) as db:
            if not airing.configure(cfg, db, body):
                return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
        return 200, {"ok": True}
    if body.get("action") == "ignore_window":
        with closing(adb(cfg)) as db:
            if not contacts.ignore_open(db, body.get("entity_id"), body.get("since"), body.get("ignore")):
                return 409, {"error": tr("spolocne.push_window_expired", lang)}
        return 200, {"ok": True}
    key, kind, entity = (body.get(k) for k in ("room", "kind", "entity"))
    previous = body.get("previous")
    prioritize = body.get("prioritize") is True
    if (not isinstance(key, str) or not isinstance(kind, str) or kind not in ENTITY
            or not isinstance(entity, str) or not ENTITY[kind].fullmatch(entity)):
        return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
    if previous is not None and (not isinstance(previous, str) or not ENTITY[kind].fullmatch(previous)):
        return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
    if prioritize and (kind != "temperature" or previous is not None):
        return 400, {"error": tr("srv.sensor_setup.invalid", lang)}
    try:
        # A newly paired window may be visible before the contact poller sees it.
        items = contacts.fetch(cfg, lang=lang) if kind == "window" else []
        if prioritize:
            exists = True  # Membership is checked against the saved room inside the lock.
        elif kind == "window":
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
            assigned = room.get("ha", [])
            if (previous is not None and previous not in assigned) or (prioritize and entity not in assigned):
                return 409, {"error": tr("srv.sensor_setup.changed", lang)}
            if previous is not None:
                room["ha"] = list(dict.fromkeys(entity if eid == previous else eid for eid in assigned))
            else:
                room["ha"] = ([entity] + [eid for eid in assigned if eid != entity])[:5]
            # Reference-room control requires the existing explicit live-feed opt-in.
            if not prioritize and not room["referencna"]:
                room["ha_live"] = True
            errs = profil.save(profile, lang=lang)
            if errs:
                return 400, {"error": errs[0]}
        elif kind == "radiator":
            import noc_radiatory
            live_cfg = load_cfg()
            mapping = radiatory.entities(live_cfg)
            existing = next((eid for eid, r in mapping.items() if r == key), None)
            if previous is not None and existing != previous:
                return 409, {"error": tr("srv.sensor_setup.changed", lang)}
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
                db.execute("BEGIN IMMEDIATE")
                if previous is not None and not db.execute(
                    "SELECT 1 FROM contacts JOIN contact_groups ON contact_groups.id=contacts.group_id "
                    "WHERE entity_id=? AND contact_groups.room=? AND enabled=1", (previous, key)
                ).fetchone():
                    return 409, {"error": tr("srv.sensor_setup.changed", lang)}
                contacts.update_contact(db, entity, group_id=gid, enabled=True, lang=lang, commit=False)
                if previous is not None and previous != entity:
                    contacts.update_contact(db, previous, enabled=False, lang=lang, commit=False)
                db.commit()
    return 200, {"ok": True, "restart_required": profil.esp_s(profile) != S,
                 "reference": kind == "temperature" and room["referencna"] and not room.get("ha_live")}
