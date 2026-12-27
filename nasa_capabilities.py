"""Read-only inventory of observable NASA and profile-mapped sensor capabilities."""
from __future__ import annotations

import json
import sqlite3
import time

import diagnostika
import profil
from common import tcq

NASA_FIELDS = tuple((key, spec[0]) for key, spec in diagnostika.NUMERIC.items()) + tuple(
    (key, name) for key, name in diagnostika.BINARY.items()
)
# Known message IDs without a verified sensor mapping. They are reported as
# capability candidates only, never requested or written on the bus.
UNMAPPED_MESSAGES = ("0x42D8", "0x42D9", "0x42D7", "0x42D4", "0x406A")


def _status(ts, now, freshness=diagnostika.FRESH_S):
    if ts is None:
        return "missing", None
    age = now - int(ts)
    if age < 0 or age >= freshness:
        return "stale", age
    return "fresh", age


def _profile(cfg):
    path = cfg.get("PROFILE_FILE") or cfg.get("PROFIL_FILE")
    try:
        return profil.load(path) if path else profil.load()
    except (OSError, ValueError, TypeError):
        return {}


def report(cfg, now=None):
    """Return a JSON-ready list of candidate sensor capabilities.

    Mapped candidates use status ``fresh``, ``stale``, or ``missing`` based on
    local collector timestamps. Unknown NASA message IDs use ``unmapped``.
    Profile ESP names are read from ``esp.entity``. For optional message IDs
    that cannot fit that schema, callers may supply
    ``NASA_OPTIONAL_ENTITIES={"0x42D8": "ESP entity name"}`` in cfg.
    This function only reads local data and does not access or modify devices.
    """
    cfg = cfg if isinstance(cfg, dict) else {}
    now = int(time.time()) if now is None else int(now)
    profile = _profile(cfg)
    candidates = []

    esp_entities = profile.get("esp", {}).get("entity", {}) if isinstance(profile, dict) else {}
    house = profile.get("house", {}) if isinstance(profile, dict) else {}
    house_sensors = house.get("sensors", {}) if isinstance(house, dict) else {}
    zones = house.get("zones", []) if isinstance(house, dict) else []
    optional_entities = cfg.get("NASA_OPTIONAL_ENTITIES", {})
    if isinstance(optional_entities, str):
        try:
            optional_entities = json.loads(optional_entities)
        except ValueError:
            optional_entities = {}
    if not isinstance(optional_entities, dict):
        optional_entities = {}

    def add(key, label, entity, group, configured=True, unmapped=False):
        candidates.append({"key": key, "label": label, "entity": entity,
                           "group": group, "configured": bool(configured),
                           "status": "unmapped" if unmapped else "missing",
                           "age_s": None, "value": None})

    for key, label in NASA_FIELDS:
        add(key, label, label, "nasa")
    for message in UNMAPPED_MESSAGES:
        entity = optional_entities.get(message)
        add("message:" + message.lower(), "NASA message " + message,
            entity if isinstance(entity, str) and entity else None, "nasa_message",
            configured=bool(entity), unmapped=not bool(entity))
    if isinstance(esp_entities, dict):
        for key, label in esp_entities.items():
            if label:
                add("profile:" + str(key), label, label, "profile")
    if isinstance(house_sensors, dict):
        for key, entity in house_sensors.items():
            add("house:" + str(key), entity, entity, "house")
    if isinstance(zones, list):
        for zone in zones:
            if not isinstance(zone, dict):
                continue
            room = zone.get("room", "zone")
            sensors = zone.get("sensors", {})
            if isinstance(sensors, dict):
                for key, entity in sensors.items():
                    add("zone:" + str(room) + ":" + str(key), entity, entity, "zone")

    # Query only entities represented in the report. Correlated subqueries avoid
    # scanning and grouping every historical sensor in the samples table.
    entities = list(dict.fromkeys(row["entity"] for row in candidates if row["entity"]))
    last_seen, latest, values = {}, {}, {}
    if entities:
        marks = ",".join("?" for _ in entities)
        try:
            freshness_rows = tcq(cfg, "SELECT v FROM meta WHERE k='freshness'")
            freshness = json.loads(freshness_rows[0][0]) if freshness_rows else {}
            if isinstance(freshness, dict):
                last_seen = {name: int(info[0]) for name, info in freshness.items()
                             if name in entities and isinstance(info, (list, tuple)) and info}
            # Collector snapshots have a timestamp index. Scan a bounded
            # fallback window when the freshness index has no matching entry.
            rows = tcq(cfg,
                "SELECT entity, ts, value FROM samples WHERE ts>=? AND ts<=? "
                "AND entity IN (" + marks + ") AND value IS NOT NULL ORDER BY ts",
                (now - 86400, now, *entities))
            for name, ts, value in rows:
                latest[name] = int(ts)
                values[name] = value
        except (sqlite3.Error, ValueError, TypeError, IndexError):
            last_seen, latest, values = {}, {}, {}

    for row in candidates:
        entity = row["entity"]
        if not entity:
            continue
        ts = last_seen.get(entity, latest.get(entity))
        state, age = _status(ts, now)
        row["status"], row["age_s"] = state, age
        row["value"] = values.get(entity) if state == "fresh" else None
    return candidates
