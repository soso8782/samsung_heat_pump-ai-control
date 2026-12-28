"""Saved vacation plans using the existing ownership-aware heating controller."""
from contextlib import closing
import datetime as dt
import math
from pathlib import Path
import sqlite3
from statistics import median
import time

import abtest
import dhw
import profil
import stats
import utlm
from common import REF_NAME, adb, get_state, is_dry, set_state

PATH = "/api/ha/v1/vacation"
KEY = "vacation_preferences"
DEFAULTS = {"days": 1, "return_time": "17:00", "target": 20.0, "pause_dhw": True, "dhw_target": None}


def preferences(c):
    return {**DEFAULTS, **(utlm._jget(c, KEY, {}) or {})}


def validate(values):
    plan = {key: values.get(key, default) for key, default in DEFAULTS.items()}
    days, clock, target = plan["days"], plan["return_time"], plan["target"]
    pause, water = plan["pause_dhw"], plan["dhw_target"]
    low, high = profil.room_target_range()
    if (type(days) is not int or not 1 <= days <= 60 or not isinstance(clock, str)
            or len(clock) != 5 or type(target) not in (int, float) or not low <= target <= high
            or target * 2 % 1 or type(pause) is not bool
            or (water is not None and (type(water) is not int or not 45 <= water <= 52 or not dhw.TUV_ON))
            or (pause and not dhw.TUV_ON)):
        raise ValueError()
    dt.time.fromisoformat(clock)
    return plan


def water_estimate(cfg, now, target):
    if target is None:
        return None
    current = dhw._bojler_now(cfg, now)
    if current is None or not 0 <= current <= 90:
        return None
    rates = []
    try:
        uri = Path(stats._db_path(cfg)).resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True, timeout=1)) as db:
            rows = db.execute(
                "SELECT a.tuv, b.tuv, b.tuv_min FROM hourly a JOIN hourly b ON b.ts=a.ts+3600 "
                "WHERE b.ts>=? AND b.tuv_min>=20 AND a.n>=45 AND b.n>=45 AND a.tuv IS NOT NULL AND b.tuv IS NOT NULL",
                (now - 30 * 86400,))
            rates = [(end - start) / minutes for start, end, minutes in rows
                     if 0.04 <= (end - start) / minutes <= 1]
    except (OSError, sqlite3.Error):
        pass
    if len(rates) < 3:
        return None
    rate = median(rates)
    minutes = math.ceil(max(0, target - current) / rate)
    return {"minutes": minutes, "samples": len(rates), "current": round(current, 1),
            "rate": round(rate, 3)}


def estimate(cfg, now, plan, baseline, until):
    rate = utlm.learn_rate(cfg, now)
    home_hours = max(0, baseline - plan["target"]) / max(rate["rate"], .05)
    water = water_estimate(cfg, now, plan["dhw_target"])
    water_minutes = min(water["minutes"], dhw.MANUAL_MAX_S // 60) if water else 0
    return {"return_at": until, "home_minutes": math.ceil(home_hours * 60),
            "home_limited": home_hours > utlm.AWAY_LEAD_MAX_H, "home_fallback": rate["fallback"],
            "water": water, "water_minutes": water_minutes,
            "water_start": until - water_minutes * 60 if water_minutes else None,
            "home_start": until - int(min(home_hours, utlm.AWAY_LEAD_MAX_H) * 3600) - water_minutes * 60}


def return_at(plan, now):
    day = dt.datetime.fromtimestamp(now).date() + dt.timedelta(days=plan["days"])
    return int(dt.datetime.combine(day, dt.time.fromisoformat(plan["return_time"])).timestamp())


def active_plan(c, now):
    away = utlm.load_away(c)
    return away if away and away.get("src") == "vacation" and now < away.get("until", 0) else None


def pause_dhw(c, now):
    away = active_plan(c, now)
    if not away or not away.get("pause_dhw"):
        return False
    return now < (away.get("water_start") or away["until"])


def prepare_dhw(cfg, c, now):
    """Use the existing guarded temporary boost once when a vacation reaches the prep window."""
    away = active_plan(c, now)
    if (not away or now < away["until"] - dhw.MANUAL_MAX_S
            or not away.get("dhw_target") or is_dry(cfg) or get_state(c, "mode") == "off"
            or abtest.active(c) or get_state(c, "dhw_boosted", "0") == "1"):
        return
    key = str(away["since"])
    if get_state(c, "vacation_dhw_attempt") == key:
        return
    estimate_now = water_estimate(cfg, now, away["dhw_target"])
    if (not estimate_now or not estimate_now["minutes"]
            or now < away["until"] - estimate_now["minutes"] * 60):
        return
    if not dhw.can_start(cfg, c)[0]:
        return
    set_state(c, "vacation_dhw_attempt", key)
    ok, _ = dhw.manual_start(cfg, c, away["dhw_target"], "Vacation", now=now)
    set_state(c, "vacation_dhw_result", key + (":started" if ok else ":unavailable"))


def view(cfg, c, now):
    away = active_plan(c, now)
    run = utlm.load_run(c)
    sample = utlm._target_sample(cfg, now)
    baseline = run.get("base") if run and run.get("base") is not None else sample
    plan = preferences(c)
    low, high = profil.room_target_range()
    if not dhw.TUV_ON:
        plan.update(pause_dhw=False, dhw_target=None)
    plan["target"] = max(low, min(high, plan["target"]))
    preview = estimate(cfg, now, plan, baseline, return_at(plan, now)) if baseline is not None and math.isfinite(baseline) and not away else None
    if away:
        away = dict(away, recovery=now >= away["home_start"],
                    water_status=(get_state(c, "vacation_dhw_result") or "").split(":")[-1]
                    if (get_state(c, "vacation_dhw_result") or "").startswith(str(away["since"]) + ":") else None)
    return {"preferences": plan, "active": away, "estimate": preview, "reference_room": REF_NAME,
            "normal_target": baseline, "limits": [low, high], "has_dhw": dhw.TUV_ON,
            "saved": bool(get_state(c, KEY))}


def handle(cfg, body=None, lang="en"):
    sk = lang == "sk"
    now = int(time.time())
    with closing(adb(cfg)) as c:
        if body is None:
            return 200, view(cfg, c, now)
        action = body.get("action")
        if action in ("preview", "save"):
            try:
                plan = validate(body)
            except ValueError:
                return 400, {"error": "Skontroluj nastavenia pobytu." if sk else "Check the vacation settings."}
            if action == "save":
                utlm._jset(c, KEY, plan)
                return 200, view(cfg, c, now)
            baseline = view(cfg, c, now)["normal_target"]
            return 200, {"estimate": estimate(cfg, now, plan, baseline, return_at(plan, now)) if baseline is not None else None}
        if action == "cancel":
            if active_plan(c, now):
                utlm.away_cancel(c)
            return 200, view(cfg, c, now)
        if action != "start":
            return 400, {"error": "Neplatná akcia." if sk else "Invalid action."}
        if active_plan(c, now):
            return 200, view(cfg, c, now)
        if (utlm.load_away(c) or not get_state(c, KEY) or is_dry(cfg) or abtest.active(c)
                or get_state(c, "mode") == "off" or get_state(c, "season", "zima") != "zima"):
            return 409, {"error": "Ulož plán. Kúrenie musí byť v zimnom režime bez iného aktívneho pobytu alebo testu."
                         if sk else "Save a plan. Heating must be in winter mode with no other away period or test running."}
        try:
            plan = validate(preferences(c))
        except ValueError:
            return 400, {"error": "Ulož platný plán." if sk else "Save a valid plan."}
        ag = utlm._agent()
        baseline = ag.room_target_current(cfg)
        current_run = utlm.load_run(c)
        if current_run and baseline == current_run.get("applied"):
            baseline = current_run.get("base")
        if baseline is None or not math.isfinite(baseline) or plan["target"] >= baseline:
            return 409, {"error": "Cieľ pri odchode musí byť nižší než aktuálny bežný cieľ."
                         if sk else "The away target must be below the normal target."}
        until = return_at(plan, now)
        recovery = estimate(cfg, now, plan, baseline, until)
        if recovery["home_start"] <= now:
            return 409, {"error": "Na tento pobyt už treba začať dokurovať. Posuň návrat alebo zmenši útlm."
                         if sk else "Recovery would already need to start. Choose a later return or a smaller setback."}
        utlm._jset(c, "utlm_away", {**plan, **recovery, "src": "vacation", "since": now, "until": until, "baseline": baseline})
        return 200, view(cfg, c, now)
