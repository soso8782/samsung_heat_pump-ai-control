"""Per-room window setbacks. Only a verified heating setpoint is owned."""
import json
import math
import time
import traceback
from contextlib import closing

import common
import contacts
import noc_radiatory as nr
import profil
import radiatory
import utlm

RULE = "vent_rule:"
LIVE = "vent_live:"
LOW = 5.0


def rules(c):
    return {k[len(RULE):]: json.loads(v) for k, v in
            c.execute("SELECT k,v FROM state WHERE k GLOB 'vent_rule:*'")}


def settings(c, room, entity):
    rule = utlm._jget(c, RULE + room, {})
    live = utlm._jget(c, LIVE + room, {})
    return dict(enabled=bool(rule.get("enabled") and rule.get("entity") == entity),
                delay=rule.get("delay", 5), resume=rule.get("resume", 0),
                phase=live.get("phase", "idle"), error=bool(live.get("error")))


def configure(cfg, c, body):
    room, entity = body.get("room"), body.get("entity")
    enabled, delay, resume = (body.get(k) for k in ("enabled", "delay", "resume"))
    if (type(enabled) is not bool or not isinstance(room, str) or room not in profil.room_keys()
            or not isinstance(entity, str) or not nr._ENT_RE.fullmatch(entity)
            or radiatory.entities(cfg).get(entity) != room
            or any(type(n) is not int or not 0 <= n <= 600 for n in (delay, resume))):
        return False
    if enabled:
        import valves
        if not any(g["room"] == room and any(s["enabled"] for s in g["sensors"]) for g in contacts.tree(c)[0]):
            return False
        fields = valves.inventory(cfg).get(entity, {}).get("fields", [])
        if not any(f["id"] == "temperature" and valves.valid_number(LOW, f["low"], f["high"], f["step"])
                   for f in fields):
            return False
    utlm._jset(c, RULE + room, dict(entity=entity, enabled=enabled, delay=delay, resume=resume))
    return True


def restore_plan(cfg, c, room, live, now):
    """Keep the daytime baseline even if a night schedule starts or ends while airing."""
    base, entity = live["original"], live["entity"]
    night = nr._load(c)
    rows = night.setdefault("rooms", {})
    old = rows.get(room, {})
    if old and (old.get("entity") != entity or not old.get("owned") or
                base not in (old.get("applied"), (old.get("pending") or {}).get("target"))):
        return base, None
    if old:
        base = old["original"]
    u = utlm.load_cfg(c)
    active = utlm.night_active(cfg, c, now, u) and u["night_scope"] != "house"
    choice = nr.selected(cfg, c, u).get(room) if active else None
    if choice and choice[0] == entity and choice[1] is not None and choice[1] < base:
        rows[room] = dict(entity=entity, original=base, applied=choice[1], owned=True)
        return choice[1], night
    rows.pop(room, None)
    return base, night if old else None


def step(cfg, c, room, rule, opened, bypass, now):
    key = LIVE + room
    old = utlm._jget(c, key, {})
    live = dict(old)
    entity = live.get("entity") or rule.get("entity")
    allowed = (rule.get("enabled") and rule.get("entity") == entity
               and radiatory.entities(cfg).get(entity) == room
               and contacts.season(c) == "zima" and common.get_state(c, "mode") == "control"
               and profil.load()["zariadenie"]["kurenie"] == "radiatory")
    want = bool(opened and allowed)
    if common.is_dry(cfg):
        return
    try:
        if not live and not want:
            return
        if live.get("phase") == "manual":
            if not want:
                live.clear()
            return
        if "original" not in live:
            if not want:
                live.clear()
                return
            if not any(event in live.get("episode", []) for event in opened):
                live = dict(entity=entity, phase="waiting", start=now)
            live["episode"] = opened
            if now - live["start"] < rule["delay"] or now < live.get("retry", 0):
                return
            value, mode = nr._read(cfg, entity)
            if mode != "heat" or not math.isfinite(value) or not LOW < value <= 35:
                live = dict(entity=entity, phase="manual")
                return
            # Recheck after network I/O, before accepting ownership.
            if not any(o["room"] == room and [o["entity_id"], o["since"]] in opened
                       for o in contacts.open_now(c, now)) or utlm._jget(c, RULE + room) != rule:
                live.clear()
                return
            live.update(original=value, phase="lowering", sent=now, attempts=1)
            utlm._jset(c, key, live)
            nr._write(cfg, entity, LOW)
            live.pop("error", None)
            return
        if want:
            live.pop("closed", None)
        elif allowed and not bypass:
            if now - live.setdefault("closed", now) < rule["resume"]:
                return
        if want and live["phase"] == "low":
            return
        if now < live.get("retry", 0):
            return
        value, mode = nr._read(cfg, entity)
        live.pop("error", None)
        if mode != "heat":
            live = dict(entity=entity, phase="manual") if want else {}
            return
        if live["phase"] == "restoring" and value == live["target"]:
            if live.get("night") is not None:
                night = nr._load(c)
                rows = night.setdefault("rooms", {})
                if live["night"]:
                    rows[room] = live["night"]
                else:
                    rows.pop(room, None)
                nr._save(c, night)
            live.clear()
            return
        if value != LOW:
            if live["phase"] == "lowering" and value == live["original"]:
                # An in-flight command can arrive after a quick close.
                if now - live["sent"] < 15:
                    live["retry"] = now + .5
                    return
                if want:
                    if live.get("attempts", 1) >= 3:
                        live.update(error=True, retry=now + 5)
                        return
                    live.update(sent=now, attempts=live.get("attempts", 1) + 1, error=True)
                    nr._write(cfg, entity, LOW)
                    return
                if now - live["sent"] < 90:
                    live["retry"] = now + 2
                    return
            live = dict(entity=entity, phase="manual") if want else {}
            return
        if want and live["phase"] != "restoring":
            live.update(phase="low")
            return
        if live["phase"] == "restoring" and now - live["sent"] < 10:
            live["retry"] = now + .5
            return
        target, night = restore_plan(cfg, c, room, live, now)
        live.update(phase="restoring", sent=now, target=target,
                    night=None if night is None else night["rooms"].get(room, {}))
        utlm._jset(c, key, live)
        nr._write(cfg, entity, target)
    except Exception as exc:
        live.update(error=True, retry=now + 3)
        print("Ventilation", room, type(exc).__name__, flush=True)
    finally:
        if old != live:
            utlm._jset(c, key, live or None)


def tick(cfg, c, now):
    configured = rules(c)
    if not configured:
        return
    active = {}
    bypass = set()
    for room, eid, state, since, seen in c.execute(
            "SELECT g.room,k.entity_id,k.state,k.since,k.last_seen FROM contacts k "
            "JOIN contact_groups g ON k.group_id=g.id WHERE k.enabled=1 AND g.room IS NOT NULL"):
        if contacts.ignored(c, eid) or state == "unavailable":
            bypass.add(room)
        elif state == "on":
            if now - (seen or 0) > 120 and common.get_state(c, "mqtt_connected") != "1":
                bypass.add(room)
            else:
                active.setdefault(room, []).append([eid, since])
    for room, rule in configured.items():
        if room not in active and not common.get_state(c, LIVE + room):
            continue
        step(cfg, c, room, rule, sorted(active.get(room, [])), room in bypass, now)


def loop():
    import fcntl
    cfg = common.load_cfg()
    with closing(common.adb(cfg)) as c, open(str(cfg["AGENT_DB"]) + ".utlm.lock", "a") as lock:
        while True:
            try:
                # Serialize with the night controller, including ticks started by the web UI.
                fcntl.flock(lock, fcntl.LOCK_EX)
                try:
                    tick(common.load_cfg(), c, time.time())
                finally:
                    fcntl.flock(lock, fcntl.LOCK_UN)
            except Exception:
                traceback.print_exc()
            time.sleep(.25)
