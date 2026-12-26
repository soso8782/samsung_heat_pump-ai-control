"""Hourly shadow decisions and opt-in, temporary room target adjustments."""
import json
import sqlite3
import time
import traceback
from contextlib import closing

import abtest
import contacts
import optimizer
import plan_dom
import stats
import tarifa
import utlm
from common import REF_ROOM, S, get_state, is_dry, set_state, tcq


def enabled(c):
    return get_state(c, "mode") == "control" and get_state(c, "prediction_auto") == "1"


def events(c):
    return json.loads(get_state(c, "prediction_log", "[]"))


def status(c):
    return dict(enabled=enabled(c), pending=bool(get_state(c, "prediction_owned")),
                events=events(c)[:168])


def record(c, item):
    old = events(c)
    set_state(c, "prediction_log", json.dumps([item] + old[:167], allow_nan=False))


def rows_for(cfg, hour):
    try:
        with closing(stats._ro(stats._db_path(cfg), timeout=2)) as db:
            db.row_factory = sqlite3.Row
            return [dict(r) for r in db.execute("SELECT * FROM hourly WHERE ts>=? AND ts<? ORDER BY ts",
                                                (hour - 60 * 86400, hour))]
    except sqlite3.Error:
        return []


def competing(cfg, c, now, base):
    return (abtest.active_state(abtest.load(c)) or tarifa._state_active(c)
            or (tarifa.enabled(cfg) and tarifa.phase_at(cfg, now)[0] != "norm")
            or utlm.load_run(c) or utlm.load_away(c)
            or (utlm.mode(c) != "off" and utlm.plan(cfg, c, now, base)["state"] != "normal"))


def guard(cfg, c, now, ag, base, delta):
    if competing(cfg, c, now, base) or contacts.season(c) != "zima" or contacts.open_now(c, now):
        return False
    if not ag.ROOM_TARGET_ENT or not ag.ROOM_TARGET_MIN <= base + delta <= ag.ROOM_TARGET_MAX:
        return False
    if ag._esp_val(cfg, "binary_sensor", ag.BEZPECNY_ENT) is not False:
        return False
    if delta < 0 and not tarifa.room_guard(cfg, c, now)[0]:
        return False
    return True


def current(ag, cfg):
    return ag.num(ag._esp_val(cfg, "number", ag.ROOM_TARGET_ENT))


def release(cfg, c, now, ag, owned):
    if is_dry(cfg):
        return
    base, value = owned["base"], owned["value"]
    actual = current(ag, cfg)
    if not plan_dom.valid(actual, ag.ROOM_TARGET_MIN, ag.ROOM_TARGET_MAX):
        return
    if actual == value:
        if now - owned.get("retry", 0) < 300:
            return
        owned["retry"] = now
        set_state(c, "prediction_owned", json.dumps(owned))
        ag.set_room_target(cfg, c, base, "Prediction", reason="prediction_restore")
        outcome = "restored"
    else:
        outcome = "restored" if actual == base else "manual"
    set_state(c, "prediction_owned", "")
    record(c, dict(ts=now, result=outcome, target=base, room=None, delta=0))


def decide(cfg, c, now, ag, rows, item):
    data = plan_dom.history(rows)
    _, pairs = optimizer._training_pairs(data)
    item["samples"] = len(pairs)
    if len(pairs) < 48:
        return "history"
    coeff = optimizer._fit([(x, y) for _, x, y in pairs])
    set_state(c, "prediction_fit", json.dumps(dict(ts=now, samples=len(pairs), coefficients=coeff)))
    plan = plan_dom.plan(cfg, c, rows, now)
    if plan["status"] != "ok":
        return plan["status"]
    base, first = plan["target"], plan["hours"][0]
    item.update(target=base, forecast=first["room"], kw=first["kw"], mae=plan["mae"])
    live = tcq(cfg, "SELECT value FROM samples WHERE entity=? AND ts BETWEEN ? AND ? ORDER BY ts DESC LIMIT 1",
               (S[REF_ROOM], now-180, now))
    if not live or not plan_dom.valid(live[0][0], 5, 35):
        return "blocked"
    room = item["room"] = live[0][0]
    # Require both a projected comfort deviation and a compatible power plan.
    if first["room"] < base - 0.25 and room < base and first["kw"] > 0:
        delta = 0.5
    elif first["room"] > base + 0.25 and room > base and first["kw"] == 0:
        delta = -0.5
    else:
        delta = 0
    item["delta"] = delta
    try:
        fault = ag.num(ag._esp_val(cfg, "sensor", ag.E_CHYBA)) if ag.E_CHYBA else None
    except (OSError, ValueError, TypeError):
        fault = None
    if fault != 0:
        return "fault"
    if coeff[3] <= 0:
        return "blocked"
    if not delta:
        return "hold"
    if (not plan_dom.valid(plan["mae"], 0, 0.3) or not 0 < coeff[1] <= 1 or coeff[2] < 0
            or abs(room - data[-1]["room"]) > 0.6 or not guard(cfg, c, now, ag, base, delta)
            or current(ag, cfg) != base or base * 2 != round(base * 2)):
        return "blocked"
    if not item["auto"] or item["mode"] != "control" or is_dry(cfg) or not enabled(c):
        return "preview"
    if int(time.time()) // 3600 != now // 3600 or now % 3600 >= 3300:
        return "blocked"
    value = base + delta
    owned = dict(base=base, value=value, until=now-now%3600+3600)
    set_state(c, "prediction_owned", json.dumps(owned))
    try:
        ag.set_room_target(cfg, c, value, "Prediction", reason="prediction")
    except Exception:
        owned["until"] = now
        set_state(c, "prediction_owned", json.dumps(owned))
        raise
    return "applied"


def tick(cfg, c, now, ag):
    now = int(now)
    hour = now - now % 3600
    mode = get_state(c, "mode", "advise")
    owned = json.loads(get_state(c, "prediction_owned", "") or "null")
    if owned:
        if (now >= owned["until"] or not enabled(c) or competing(cfg, c, now, owned["base"])
                or contacts.season(c) != "zima" or contacts.open_now(c, now)):
            release(cfg, c, now, ag, owned)
        return
    if mode not in ("advise", "control") or int(get_state(c, "prediction_hour", "0")) >= hour:
        return
    if now - int(get_state(c, "prediction_attempt", "0")) < 300:
        return
    set_state(c, "prediction_attempt", now)
    rows = rows_for(cfg, hour)
    if (not rows or rows[-1]["ts"] != hour-3600) and now-hour < 900:
        return
    set_state(c, "prediction_hour", hour)
    item = dict(ts=now, mode=mode, auto=enabled(c), delta=0)
    try:
        item["result"] = decide(cfg, c, now, ag, rows, item)
    except Exception:
        traceback.print_exc()
        item["result"] = "error"
    record(c, item)


def preview(cfg, c, ag):
    now = int(time.time())
    item = dict(ts=now, mode=get_state(c, "mode", "advise"), auto=False, delta=0)
    item["result"] = decide(cfg, c, now, ag, rows_for(cfg, now-now%3600), item)
    return item
