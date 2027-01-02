"""Admin controls for HA radiator thermostats. Discover capabilities on every write."""
from contextlib import closing
import math
import re
import time

import noc_radiatory as nr
import profil
import radiatory
import room_feed
import utlm
from common import adb, get_targets, is_dry

PATH = "/api/ha/v1/valves"
# Never interpolate browser input into a Home Assistant template.
TEMPLATE = """
{%- set ns = namespace(rows=[], extras=[]) -%}
{%- for s in states.climate -%}
{%- set d = device_id(s.entity_id) -%}
{%- set ns.extras = [] -%}
{%- if d -%}
{%- for e in expand(device_entities(d)) if e.domain in ['sensor','binary_sensor','switch','select','number','text','button'] -%}
{%- set a=e.attributes -%}
{%- set ns.extras=ns.extras+[[e.entity_id,e.name,e.state,a.unit_of_measurement|default(''),a.min|default(none),a.max|default(none),a.step|default(none),a.options|default([])]] -%}
{%- endfor -%}
{%- endif -%}
{%- set ns.rows=ns.rows+[[s.entity_id,s.name,area_name(s.entity_id),device_attr(d,'model') if d else '',s.state,s.attributes,ns.extras]] -%}
{%- endfor -%}
{{ ns.rows | tojson }}
"""
CONTROLS = {
    "switch": ("child_lock", "window_detection", "valve_detection", "schedule", "frost_protection",
               "open_window_detection", "boost", "window_open_detection"),
    "select": ("sensor", "temperature_sensor", "display_brightness", "child_lock"),
    "number": ("external_temperature_input", "away_preset_temperature", "local_temperature_calibration",
               "temperature_offset", "comfort_temperature", "eco_temperature", "boost_duration"),
    "text": ("schedule_settings",),
    "button": ("calibrate", "identify"),
}
LEGACY = {"spalna": "bedroom", "detska": "kids"}


def ha_inventory(cfg):
    raw = room_feed.post(cfg, "template", {"template": TEMPLATE})
    if not isinstance(raw, list):
        raise ValueError()
    mapped = radiatory.entities(cfg)
    result = {}
    for entity, name, area, model, mode, a, extra in raw:
        if not nr._ENT_RE.fullmatch(entity):
            continue
        if entity not in mapped and not re.search(r"radi[aá]tor|hlavic|\btrv\b|\btrv[_-]", f"{entity} {name} {model}", re.I):
            continue
        key = mapped.get(entity, entity)
        fields = []
        def field(id, kind, value, label, unit="", low=None, high=None, step=None, options=None):
            fields.append(dict(id=id, kind=kind, value=value, label=label, unit=unit,
                               low=low, high=high, step=step, options=options or []))
        modes = [x for x in a.get("hvac_modes", []) if x in ("heat", "off", "auto")]
        if modes:
            field("mode", "select", mode, "mode", options=modes)
        if a.get("preset_modes"):
            field("preset", "select", a.get("preset_mode"), "preset", options=a["preset_modes"])
        unit = a.get("temperature_unit", "°C")
        if unit == "°C" and "temperature" in a:
            field("temperature", "number", a["temperature"], "target", unit,
                  a.get("min_temp", 5), a.get("max_temp", 35), a.get("target_temp_step") or .5)
        for k in ("valve_position", "valve_opening_degree", "position_percent"):
            if k in a:
                field(k, "read", a[k], "opening", "%")
                break
        for eid, label, value, u, low, high, step, options in extra:
            if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", eid):
                continue
            domain = eid.split(".")[0]
            suffix = next((s for s in CONTROLS.get(domain, ()) if eid.endswith("_" + s)), None)
            if domain not in ("sensor", "binary_sensor") and not suffix:
                continue
            if domain == "text" and not eid.endswith("_schedule_settings"):
                continue
            kind = domain if suffix and value != "unavailable" else "read"
            field(eid, kind, value, suffix or label, u, low, high, step, options)
        result[entity] = dict(entity=entity, key=key, name=name, area=area or "", model=model,
                              current=a.get("current_temperature"), unit=unit, mode=mode,
                              target=a.get("temperature"), fields=fields)
    return result


def inventory(cfg):
    import z2m_link
    direct = z2m_link.snapshot(cfg)
    try:
        result = ha_inventory(cfg)
    except (OSError, RuntimeError, ValueError, KeyError):
        if not direct:
            raise
        result = {}
    mapped = radiatory.entities(cfg)
    for eid, row in direct.items():
        if not eid.startswith("climate.") or not row["target"]:
            continue
        data = row["data"]
        goal = data.get(row["target"])
        mode = data.get("system_mode", "unavailable")
        if eid not in result:
            controls = row["controls"]
            fields = [
                dict(id="mode",kind="select",label="mode",unit="",options=controls["system_mode"]["values"],value=mode),
                dict(id="temperature",kind="number",label="target",unit="°C",options=[],low=5,high=30,
                     step=.5,value=goal)]
            for prop, spec in controls.items():
                if prop=="preset" and prop in data and spec.get("values"):
                    fields.append(dict(id=prop, kind="select",label=prop,options=spec["values"],unit="",value=data[prop]))
                if "value_on" in spec and prop in data:
                    fields.append(dict(id="switch."+eid.split(".")[1]+"_"+prop, kind="switch",label=prop,
                                       options=[], unit="", value="on" if data[prop]==spec["value_on"] else "off"))
            if "battery" in data:
                fields.append(dict(id="sensor."+eid.split(".")[1]+"_battery",kind="read",
                                   label="battery",unit="%",value=data["battery"]))
            result[eid] = dict(entity=eid, key=mapped.get(eid,eid), name=row["name"], area="", model="Zigbee2MQTT",
                               unit="°C", fields=fields, mode=mode, target=goal, current=data.get("local_temperature"))
        if data:
            device=result[eid]
            device.update(mode=mode, target=goal, transport="MQTT", current=data.get("local_temperature",device.get("current")))
            for field in device["fields"]:
                if field["id"] in ("mode","temperature"):
                    field["value"] = mode if field["id"]=="mode" else goal
                elif field["id"]=="preset" and data.get("preset") in field["options"]:
                    field["value"] = data["preset"]
                elif field["kind"]=="switch" and field["label"] in data and field["label"] in row["controls"]:
                    field["value"]="on" if data[field["label"]]==row["controls"][field["label"]]["value_on"] else "off"
    return result


def view(cfg, c, devices):
    now = int(time.time())
    schedule = utlm.load_cfg(c)
    runtime = nr.status(c)
    run = utlm.load_run(c) or {}
    house_active = run.get("feature") == "night" and not run.get("ovr")
    water_active = utlm._jget(c, "noc_voda", {}).get("phase") == "active" and not utlm.load_away(c)
    rules = nr.rules(c)
    names = {r["kluc"]: r["nazov"] for r in profil.load()["izby"]}
    temperatures = utlm.room_temps(cfg, now)
    targets = get_targets(c)
    limits = utlm.night_targets(c)
    for row in devices.values():
        key = row["key"]
        legacy = LEGACY.get(key)
        rule = rules.get(key, {})
        entry = runtime["rooms"].get(key, {})
        row.update(room=names.get(key) or row["area"] or row["name"],
                   enabled=rule.get("enabled", bool(legacy)) and rule.get("entity", row["entity"]) == row["entity"],
                   goal=schedule[legacy] if legacy else rule.get("goal", 21),
                   manual=bool(entry.get("manual")), owned=bool(entry.get("owned")),
                   original=entry.get("original"), error=runtime["errors"].get(key),
                   measured=temperatures.get(key))
    extra = utlm._jget(c, "night_minima", {}) or {}
    rooms = [dict(key=k, name=names.get(k, k), day=t["min"], effective=limits[k]["min"],
                  minimum=schedule[utlm.NIGHT_LIMITS[k]] if k in utlm.NIGHT_LIMITS else extra.get(k))
             for k, t in targets.items() if t.get("min") is not None]
    return dict(devices=list(devices.values()), rooms=rooms, night_scope=schedule["night_scope"],
                active=runtime["active"] or house_active or water_active,
                automatic=schedule["sleep_auto"] and utlm.mode(c) == "control",
                schedule={k: schedule[k] for k in ("start", "wake", "start_we", "wake_we")}, dry=is_dry(cfg))


def valid_number(x, low, high, step):
    return (all(type(v) in (float, int) and math.isfinite(v) for v in (x, low, high, step))
            and low <= x <= high and step > 0 and abs((x-low)/step - round((x-low)/step)) < 1e-6)


def service(row, key, value):
    """Only allow advertised controls belonging to this specific device."""
    field = next((f for f in row["fields"] if f["id"] == key), None)
    if not field or row["mode"] in ("unknown", "unavailable"):
        raise ValueError()
    kind = field["kind"]
    if kind == "select" and isinstance(value, str) and value in field["options"]:
        if key in ("mode", "preset"):
            attr = "hvac_mode" if key == "mode" else "preset_mode"
            return "climate/set_" + attr, {"entity_id": row["entity"], attr: value}
        return "select/select_option", {"entity_id": key, "option": value}
    if kind == "number" and valid_number(value, field["low"], field["high"], field["step"]):
        if key == "temperature":
            return "climate/set_temperature", {"entity_id": row["entity"], "temperature": value}
        return "number/set_value", {"entity_id": key, "value": value}
    if kind == "switch" and value in ("on", "off"):
        return "switch/turn_" + value, {"entity_id": key}
    if kind == "text" and isinstance(value, str) and (field["low"] or 1) <= len(value) <= (field["high"] or 255):
        return "text/set_value", {"entity_id": key, "value": value}
    if kind == "button" and value is True:
        return "button/press", {"entity_id": key}
    raise ValueError()


def update(cfg, c, devices, body):
    action = body.get("action")
    if action == "minimum":
        key, value = body.get("room"), body.get("value")
        if key not in get_targets(c) or "value" not in body or (value is not None and not valid_number(value, 15, 30, .5)):
            raise ValueError()
        c.execute("BEGIN IMMEDIATE")
        if key in utlm.NIGHT_LIMITS:
            utlm.save_cfg_state(c, dict(utlm.load_cfg(c), **{utlm.NIGHT_LIMITS[key]: value}))
        else:
            limits = utlm._jget(c, "night_minima", {}) or {}
            limits[key] = value
            utlm._jset(c, "night_minima", limits)
        return
    row = devices.get(body.get("entity"))
    if not row:
        raise ValueError()
    key = row["key"]
    if action == "night":
        enabled, goal = body.get("enabled"), body.get("goal")
        target = next((f for f in row["fields"] if f["id"] == "temperature"), None)
        if type(enabled) is not bool or not valid_number(goal, 15, 30, .5):
            raise ValueError()
        if enabled and (not target or not valid_number(goal, target["low"], target["high"], target["step"])):
            raise ValueError()
        c.execute("BEGIN IMMEDIATE")
        rules = nr.rules(c)
        rules[key] = dict(entity=row["entity"], enabled=enabled, goal=goal)
        if key in LEGACY:
            import json
            schedule = dict(utlm.load_cfg(c), **{LEGACY[key]: goal})
            c.execute("INSERT OR REPLACE INTO state VALUES(?,?)", ("utlm_cfg", json.dumps(schedule)))
        utlm._jset(c, "night_valves", rules)
        return
    if action != "control" or is_dry(cfg):
        raise ValueError()
    path, data = service(row, body.get("field"), body.get("value"))
    import z2m_link
    field = body["field"]
    if path.startswith("switch/"):
        field = next(f["label"] for f in row["fields"] if f["id"] == field)
    if field in ("temperature", "mode", "preset", "child_lock", "window_detection", "valve_detection", "schedule"):
        if z2m_link.command(cfg, row["entity"], field, body["value"]):
            return
    if row["model"] == "Zigbee2MQTT":
        raise ValueError("HA unavailable")
    room_feed.post(cfg, "services/" + path, data)


def handle(cfg, body=None, lang="sk"):
    try:
        if body is not None and body.get("action") == "scope":
            import app
            return app.utlm_post(cfg, {"night_scope": body.get("value")}, "admin", lang)
        devices = inventory(cfg)
        with closing(adb(cfg)) as c:
            if body is not None:
                update(cfg, c, devices, body)
                return 200, {"ok": True}
            return 200, view(cfg, c, devices)
    except (OSError, KeyError, ValueError, TypeError, OverflowError):
        return 400 if body else 503, {"error": "Skontroluj spojenie s HA a povolené hodnoty." if lang == "sk"
                else "Check the HA connection and supported values."}
