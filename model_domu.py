"""Empirical, advisory-only building model. No ESP writes or automatic A/B tests."""
import datetime
import sqlite3
import time
from collections import defaultdict
from contextlib import closing
from statistics import median

import abtest
import diagnostika
import profil
import plan_dom
import stats
from common import P, REF_ROOM, ROOM_NAMES, adb


def middle(xs, minimum=8, digits=2):
    return round(median(xs), digits) if len(xs) >= minimum else None


def matched(groups, minimum=12):
    """Difference of medians within matched bins. Weight by smaller group."""
    diffs = []
    for before, after in groups.values():
        n = min(len(before), len(after))
        if n >= 4:
            diffs.extend([median(after) - median(before)] * n)
    return middle(diffs, minimum)


def learn(hours, weather, names, ref, split=None, blocked=False):
    """Rates use only consecutive complete hours in the same operating mode."""
    levels = defaultdict(lambda: defaultdict(list))
    rooms = {key: defaultdict(list) for key in names}
    outside = defaultdict(lambda: [[], []])
    sun = defaultdict(lambda: [[], []])
    wind = defaultdict(lambda: [[], []])
    before_after = {key: defaultdict(lambda: [[], []]) for key in names}
    loss, lift = [], []
    for h, n in zip(hours, hours[1:]):
        if n["ts"] - h["ts"] != 3600 or any((r.get("n") or 0) < 45 for r in (h, n)):
            continue
        if any(r.get(k) is None for r in (h, n) for k in ("vonku", ref, "beh_min", "tuv_min")):
            continue
        if any(r["tuv_min"] > 0 or (r.get("odmraz_min") or 0) > 0 for r in (h, n)):
            continue
        t = h["vonku"]
        delta = h[ref] - t
        change = n[ref] - h[ref]
        if delta < 5 or abs(change) > 2 or abs(n["vonku"] - t) > 3:
            continue
        band = 5 * round(t / 5)
        stable = min(h.get("kurenie_min") or 0, n.get("kurenie_min") or 0) >= 45
        off = h["beh_min"] == n["beh_min"] == 0
        if not (stable or off):
            continue
        weather_h = weather.get(h["ts"], {})
        daytime = time.localtime(h["ts"]).tm_hour
        night = daytime <= 5 or daytime >= 21
        if off and night:
            levels[band]["cool"].append(-change)
            if split:
                outside[band][int(h["ts"] >= split)].append(-change)
        if stable:
            levels[band]["warm"].append(change)
            q = h.get("q_kwh")
            if q is not None and 0 < q <= 40:
                if night and abs(change) <= 0.15:
                    loss.append(q * 1000 / delta)
                if change >= 0.2:
                    lift.append(q / change)
            if h.get("tw2") is not None and h.get("ciel") is not None and 15 <= h["tw2"] <= 70:
                err = h[ref] - h["ciel"]
                if abs(err) <= 0.3 and abs(change) <= 0.15:
                    levels[band]["water"].append(h["tw2"])
                levels[band]["error"].append(err)
            if q is not None and q > 0 and abs(change) <= 0.15:
                # Match indoor/outdoor difference, compare only night wind or daytime sun.
                group = round(delta / 2)
                if night and "wind" in weather_h:
                    wind[group][int(weather_h["wind"] >= 4)].append(q)
                if 9 <= daytime <= 15 and "sun" in weather_h:
                    sun[group][int(weather_h["sun"] >= 250)].append(q)
        for key in names:
            if h.get(key) is None or n.get(key) is None:
                continue
            step = n[key] - h[key]
            if abs(step) > 2:
                continue
            if stable:
                rooms[key]["response"].append(step)
                if night and split:
                    before_after[key][band][int(h["ts"] >= split)].append(h[key] - h[ref])
            if off and night:
                rooms[key]["cool"].append(-step)

    bands = []
    for band, data in sorted(levels.items()):
        water = sorted(data["water"])
        # Observed lower quartile avoids recommending a single anomalous minimum.
        target = round(water[len(water) // 4], 1) if len(water) >= 12 else None
        err = middle(data["error"], 24)
        step = None
        if not blocked and target is not None and err is not None:
            step = -0.5 if err > 0.35 else (0.5 if err < -0.35 else 0)
        bands.append({"temp": band, "cool": middle(data["cool"]), "warm": middle(data["warm"]),
                      "water": target, "n": len(water), "step": step})
    return {"loss": middle(loss, 24, 1), "lift": middle(lift), "bands": bands, "blocked": blocked,
            "sun": matched(sun), "wind": matched(wind), "split": split, "cool_diff": matched(outside),
            "rooms": [{"name": name, "warm": middle(rooms[key]["response"]), "cool": middle(rooms[key]["cool"]),
                       "diff": matched(before_after[key]) if key != ref else None} for key, name in names.items()]}


def report(cfg, now=None):
    now = int(time.time()) if now is None else now
    hours, weather = [], defaultdict(lambda: defaultdict(list))
    rows = diagnostika.trend_rows(cfg, now)
    for ts, data in rows:
        for key in ("sun", "wind"):
            if key in data:
                weather[ts - ts % 3600][key].append(data[key])
    avg = {t: {k: median(v) for k, v in d.items() if len(v) >= 6} for t, d in weather.items()}
    try:
        with closing(stats._ro(stats._db_path(cfg))) as db:
            db.row_factory = sqlite3.Row
            hours = [dict(r) for r in db.execute("SELECT * FROM hourly WHERE ts>=? AND ts<? ORDER BY ts",
                                                (now - 60 * 86400, now - now % 3600))]
    except sqlite3.Error:
        pass
    with closing(adb(cfg)) as c:
        blocked = abtest.active(c)
        plan = plan_dom.plan(cfg, c, hours, now)
    split = None
    if cfg.get("INSULATION_DATE"):
        try:
            split = stats._midnight(datetime.date.fromisoformat(cfg["INSULATION_DATE"]))
        except ValueError:
            pass
    names = {k: ROOM_NAMES[k] for k in profil.room_keys(P)}
    return {"plan": plan, "house": learn(hours, avg, names, REF_ROOM, split, blocked), "trend": diagnostika.compare(rows, now)}
