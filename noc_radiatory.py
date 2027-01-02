"""Nightly, ownership-aware Home Assistant radiator setpoint controller.

Called by the watchdog once per minute. All state is kept in the agent database so
restarts do not lose the original setpoints or overwrite a user's later changes.
"""
import datetime
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import radiatory
import ha_auth
from common import get_state, is_dry, set_state

_STATE_KEY = "noc_radiatory"
_ENTITIES = {"spalna": ("climate.spalna_radiator", "bedroom"), "detska": ("climate.detska_radiator", "kids")}
_ENT_RE = re.compile(r"^climate\.[a-z0-9_]+$")
_TIMEOUT = 3
_RESTORE_AUDIT_KEY = "restore_audit"
_RESTORE_AUDIT_MAX_EVENTS = 64
_RESTORE_AUDIT_MAX_AGE = 90 * 24 * 60 * 60


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _load(c):
    try:
        obj = json.loads(get_state(c, _STATE_KEY, "{}") or "{}")
        return obj if isinstance(obj, dict) else {}
    except (TypeError, ValueError):
        return {}


def _save(c, obj):
    set_state(c, _STATE_KEY, json.dumps(obj, ensure_ascii=False, separators=(",", ":")))


def _record_restore(state, now, room, entity, target, write_acknowledged):
    """Keep a bounded record of successful HA readbacks after restoration.

    A successful service POST is recorded separately from readback evidence.
    The readback is what confirms the observed goal, while the POST result only
    means HA returned a successful HTTP response.
    """
    events = state.get(_RESTORE_AUDIT_KEY)
    if not isinstance(events, list):
        events = []
    cutoff = float(now) - _RESTORE_AUDIT_MAX_AGE
    retained = [event for event in events if isinstance(event, dict)
                and isinstance(event.get("ts"), (int, float)) and event["ts"] >= cutoff]
    retained.append({
        "ts": int(now),
        "date": _today(now),
        "room": room,
        "entity": entity,
        "target": round(float(target), 1),
        "confirmation": "readback_observed",
        "write_acknowledged": bool(write_acknowledged),
    })
    state[_RESTORE_AUDIT_KEY] = retained[-_RESTORE_AUDIT_MAX_EVENTS:]


def _entity_map(cfg):
    """Resolve the original two room aliases for backwards compatibility."""
    found = radiatory.entities(cfg)
    out = {}
    for room, (default_entity, _u_key) in _ENTITIES.items():
        entity = str(cfg.get("RADIATOR_" + room.upper(), default_entity)).strip()
        if _ENT_RE.fullmatch(entity) and found.get(entity) == room:
            out[room] = entity
    return out


def rules(c):
    try:
        data = json.loads(get_state(c, "night_valves", "{}"))
        return data if isinstance(data, dict) else {}
    except (ValueError, TypeError):
        return {}


def selected(cfg, c, u):
    """Keep legacy schedules until edited. Additional devices require explicit opt-in."""
    legacy = _entity_map(cfg)
    mapped = radiatory.entities(cfg)
    selected = {k: (e, _target(u, _ENTITIES[k][1])) for k, e in legacy.items()}
    for key, rule in rules(c).items():
        selected.pop(key, None)
        entity = rule.get("entity", "")
        if not rule.get("enabled") or not _ENT_RE.fullmatch(entity) or mapped.get(entity, entity) != key:
            continue
        goal = _target(u, _ENTITIES[key][1]) if key in _ENTITIES else _target(rule, "goal")
        if goal is not None:
            selected[key] = (entity, goal)
    return selected


def _request(cfg, method, path, body=None):
    url = str(cfg.get("HA_URL") or "").rstrip("/")
    token = str(cfg.get("HA_TOKEN") or "").strip()
    if not url or not token:
        raise OSError("Home Assistant URL/token missing")
    ha_auth.check(url, token)
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url + path, data=data, method=method, headers={
        "Authorization": "Bearer " + token,
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    try:
        with urllib.request.build_opener(_NoRedirect).open(req, timeout=_TIMEOUT) as response:
            raw = response.read(200000)
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            ha_auth.failed(url, token)
        raise OSError("Home Assistant HTTP %s" % e.code) from e
    if not raw:
        return None
    return json.loads(raw.decode("utf-8"))


def _read(cfg, entity):
    import z2m_link
    direct = z2m_link.valve(cfg, entity)
    if direct is not None:
        return direct
    data = _request(cfg, "GET", "/api/states/" + urllib.parse.quote(entity, safe="."))
    if not isinstance(data, dict) or data.get("state") in ("unknown", "unavailable", None):
        raise OSError("radiator state unavailable: " + entity)
    try:
        current = float(data["attributes"]["temperature"])
    except (KeyError, TypeError, ValueError):
        raise OSError("radiator setpoint unavailable: " + entity)
    if not 5 <= current <= 35:
        raise OSError("invalid radiator target")
    mode = str(data.get("state") or "").lower()
    return current, mode


def _write(cfg, entity, target):
    import z2m_link
    if z2m_link.command(cfg, entity, "temperature", target):
        return
    _request(cfg, "POST", "/api/services/climate/set_temperature", {
        "entity_id": entity, "temperature": target,
    })


def _target(u, room):
    try:
        x = float(u[room])
    except (TypeError, ValueError, KeyError):
        return None
    if x != x or abs(x) == float("inf") or not 5 <= x <= 35:
        return None
    return round(x, 1)


def _today(now):
    return datetime.date.fromtimestamp(float(now)).isoformat()


def tick(cfg, c, now, active, u):
    """Apply lower room setpoints while active, restore owned setpoints when inactive.

    Per-room entries keep original, applied, and owned. A changed live setpoint
    relinquishes ownership immediately, preserving a user's manual edit.
    """
    state = _load(c)
    if not active and not state.get("rooms") and not state.get("active"):
        return
    state.setdefault("rooms", {})
    state["date"] = _today(now)  # day marker also bounds stale status on each daily rollover
    state["last_tick"] = int(now)
    state["active"] = bool(active)
    state["errors"] = {}
    dry = is_dry(cfg)
    choices = selected(cfg, c, u or {}) if active else {}
    entities = {key: pair[0] for key, pair in choices.items()}
    # A config change during a tick must never discard the original target.
    # An existing schedule retains its HA entity until it restores that target.
    for room, row in state["rooms"].items():
        if isinstance(row, dict):
            previous = row.get("entity")
            if isinstance(previous, str) and _ENT_RE.fullmatch(previous):
                for other in list(entities):
                    if other != room and entities[other] == previous:
                        del entities[other]
                entities[room] = previous

    # No stored snapshot means no reason to contact HA on an inactive minute.
    if not active and not state["rooms"]:
        _save(c, state)
        return

    for room, entity in entities.items():
        airing = json.loads(get_state(c, "vent_live:" + room, "{}"))
        if airing.get("entity") == entity and "original" in airing:
            continue  # The ventilation controller restores the applicable schedule.
        entry = state["rooms"].get(room)
        if not isinstance(entry, dict):
            entry = {}
        participating = room in choices and choices[room][0] == entity
        if not participating and not entry:
            continue
        try:
            current, hvac_mode = _read(cfg, entity)
            if hvac_mode != "heat" or (entry and entry.get("entity") != entity):
                if entry:
                    entry.update(owned=False, manual=True)
                if not participating:
                    state["rooms"].pop(room, None)
                continue
            pending = entry.pop("pending", None)
            if pending:
                if abs(current - pending["target"]) <= 0.11:
                    entry["applied"] = pending["target"]
                elif abs(current - pending["previous"]) > 0.11:
                    entry.update(owned=False, manual=True)
            if entry.get("applied") is not None and abs(current - entry["applied"]) > 0.11:
                entry.update(owned=False, manual=True)
            if not participating:
                restore_acknowledged = False
                if entry.get("owned") and entry.get("applied") is not None:
                    if dry:
                        continue
                    entry["restoring"] = True
                    _save(c, state)
                    original = entry["original"]
                    if abs(current - original) > 0.11:
                        _write(cfg, entity, original)
                        restore_acknowledged = True
                        if not _confirmed(cfg, entity, original):
                            raise OSError("radiator restore verification failed")
                    _record_restore(state, now, room, entity, original, restore_acknowledged)
                state["rooms"].pop(room, None)
                continue
            if not entry:
                entry = {"original": current, "applied": None, "owned": True, "entity": entity}
                state["rooms"][room] = entry
            desired = choices[room][1]
            if not entry["owned"] or desired is None:
                continue
            desired = min(desired, entry["original"])
            if abs(current - desired) <= 0.11:
                if entry["applied"] is None:
                    # No change yet. A lower schedule edited later tonight may still apply.
                    state["rooms"].pop(room, None)
                continue
            if dry:
                entry["dry_run_target"] = desired
                continue
            # Persist before the POST. A delayed ACK or process restart must not
            # lose the original goal before the morning restore.
            entry["pending"] = {"previous": current, "target": desired}
            _save(c, state)
            _write(cfg, entity, desired)
            if not _confirmed(cfg, entity, desired):
                raise OSError("radiator setpoint verification failed")
            entry["applied"] = desired
            entry.pop("pending", None)
        except Exception as e:
            state["errors"][room] = str(e)[:240]
            # Preserve the snapshot so the next minute can retry.
            if entry:
                if not participating and entry.get("owned") and (entry.get("applied") is not None or entry.get("pending")):
                    entry["restoring"] = True
                state["rooms"][room] = entry
    _save(c, state)


def _confirmed(cfg, entity, target):
    """Allow HA to publish a delayed update from the radiator."""
    for delay in (0, 1, 2):
        if delay:
            time.sleep(delay)
        try:
            actual, mode = _read(cfg, entity)
        except (OSError, ValueError):
            continue
        if mode != "heat":
            return False
        if abs(actual - target) <= 0.11:
            return True
    return False


def status(c):
    """JSON-serializable status with active, date, last_tick, rooms, and errors."""
    state = _load(c)
    return {
        "active": bool(state.get("active", False)),
        "date": state.get("date"),
        "last_tick": state.get("last_tick"),
        "rooms": state.get("rooms", {}) if isinstance(state.get("rooms"), dict) else {},
        "errors": state.get("errors", {}) if isinstance(state.get("errors"), dict) else {},
        "restore_audit": state.get(_RESTORE_AUDIT_KEY, []) if isinstance(state.get(_RESTORE_AUDIT_KEY), list) else [],
    }
