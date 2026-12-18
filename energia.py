"""Interval accounting. The estimate, external meter and outdoor NASA registers
have different boundaries. Never splice them or add a heater to a metered total."""
import datetime
import math
import sqlite3
import time
from collections import Counter, defaultdict
from contextlib import closing

import abtest
import diagnostika as diag
import ha_cost
import meranie
import stats
from common import S, adb

SOURCES = {"meter": meranie.POWER, "nasa": diag.NUMERIC["prikon_jednotky"][0],
           "nasa_all": diag.NUMERIC["prikon_spolu"][0], "estimate": S.get("prikon")}
HEATERS = {"dohrev_kur": "BACKUP_HEATER_KW", "dohrev_tuv": "BOOSTER_HEATER_KW"}
MODES = ("room", "tank", "defrost", "idle", "unknown")


def validate(body):
    if set(body) != set(meranie.SENSORS) | set(HEATERS.values()) | {"PUMP_SOURCE", "PUMP_HEAT", "INSULATION_DATE"}:
        raise ValueError()
    out = {}
    for key, raw in body.items():
        if not isinstance(raw, str) or len(raw) > 168:
            raise ValueError()
        v = raw.strip()
        if key in meranie.SENSORS and v and not meranie.valid_id(v):
            raise ValueError()
        if key == "PUMP_SOURCE" and v not in SOURCES:
            raise ValueError()
        if key == "PUMP_HEAT" and v not in ("profile", "flow", "nasa_heat"):
            raise ValueError()
        if key in HEATERS.values() and v:
            n = float(v.replace(",", "."))
            if not 0 < n <= 30:
                raise ValueError()
            v = str(n)
        if key == "INSULATION_DATE" and v:
            v = datetime.date.fromisoformat(v).isoformat()
        out[key] = v
    if out["PUMP_SOURCE"] == "meter" and not out["PUMP_METER_ENTITY"]:
        raise ValueError()
    return out


def settings(cfg):
    opts = {k: cfg.get(k, "") for k in (*meranie.SENSORS, *HEATERS.values(), "INSULATION_DATE")}
    opts.update(PUMP_SOURCE=cfg.get("PUMP_SOURCE", "estimate"), PUMP_HEAT=cfg.get("PUMP_HEAT", "profile"))
    return opts


def mode(p):
    if p.get("odmraz") == 1:
        return "defrost"
    if p.get("frekvencia") == 0:
        return "idle"
    if not p.get("frekvencia") or "tank" not in p or "odmraz" not in p:
        return "unknown"
    return "tank" if p["tank"] else "room"


def thermal(p, choice, fixed, flows):
    if choice == "nasa_heat":
        q = p.get("tepelny_vykon")
        return (q / 1000 if q is not None else None), choice
    if choice == "flow":
        f, src = p.get("prietok"), "flow"
    else:
        f, src = stats.flow_for(mode(p), p.get("sensor"), fixed, flows)
    if not stats.flow_ok(f) or not all(-10 <= p.get(k, -99) <= 95 for k in ("tw1", "tw2")):
        return None, None
    return stats.pth_kw(f, p["tw2"], p["tw1"]), src


def summarize(cfg, points, start, end, k=None, flows=None):
    """Use at most 90 s between consecutive snapshots. A gap carries no energy.
    Keep negative heat during defrost. COP only covers paired compressor minutes."""
    source = cfg.get("PUMP_SOURCE", "estimate")
    heat = cfg.get("PUMP_HEAT", "profile")
    fixed = stats.cfg_flows(cfg)
    rate = ha_cost.tariff_at(cfg, start)[0]
    seconds, watts, split, heat_src = Counter(), Counter(), Counter(), Counter()
    runs, events = 0, []
    last = last_ts = cycle = None
    run_s = good_s = paired_w = thermal_kwh = 0
    for ts, p in points:
        if ts < start or ts > end:
            continue
        dt = ts - last_ts if last_ts is not None else 0
        if not 0 < dt <= 90:
            cycle = None
        else:
            if last.get("frekvencia") == 0 and p.get("frekvencia", 0) > 0:
                runs += 1
            if "frekvencia" in p and "frekvencia" in last:
                seconds["freq"] += dt
            m = mode(last)
            for name in SOURCES:
                w = last.get(name)
                if w is None or not 0 <= w <= 50000 or name not in p:
                    continue
                if name == "estimate":
                    w *= k or 1
                seconds[name] += dt
                watts[name] += w * dt
                if name == source:
                    split[m] += w * dt
            for key in HEATERS:
                if key in last and key in p:
                    seconds[key + "_known"] += dt
                    if last[key]:
                        seconds[key] += dt
            if last.get("odmraz") == 1:
                if cycle is None:
                    cycle = {"ts": last_ts, "s": 0, "wh": 0, "covered": 0, "min_hx": None,
                             "phases": [], "open": True}
                    events.append(cycle)
                cycle["s"] += dt
                if last.get("faza") is not None and last["faza"] not in cycle["phases"]:
                    cycle["phases"].append(int(last["faza"]))
                if last.get("vymennik") is not None:
                    old = cycle["min_hx"]
                    cycle["min_hx"] = min(old, last["vymennik"]) if old is not None else last["vymennik"]
                if source in last and source in p:
                    cycle["wh"] += last[source] * dt / 3600 * ((k or 1) if source == "estimate" else 1)
                    cycle["covered"] += dt
                if p.get("odmraz") == 0:
                    cycle["open"] = False
            else:
                cycle = None
            if last.get("odmraz") in (0, 1):
                seconds["defrost_known"] += dt
            if last.get("frekvencia", 0) > 0 or m == "defrost":
                run_s += dt
                q, src = thermal(last, heat, fixed, flows)
                w = last.get(source)
                # Electrical backup contaminates compressor-only efficiency.
                if (q is not None and w is not None and 0 < w <= 50000 and source in p
                        and not any(last.get(h) for h in HEATERS) and -40 <= q <= 60):
                    thermal_kwh += q * dt / 3600
                    paired_w += w * dt * ((k or 1) if source == "estimate" else 1)
                    good_s += dt
                    heat_src[src] += dt
        last, last_ts = p, ts
    span = max(1, end - start)
    totals = {s: round(watts[s] / 3600000, 3) if seconds[s] else None for s in SOURCES}
    el = totals.get(source)
    coverage = {key: round(100 * seconds[key] / span, 1) for key in SOURCES}
    ok = run_s >= 300 and good_s >= 0.9 * run_s and paired_w >= 180000 and thermal_kwh > 0
    heaters = {}
    for key, config in HEATERS.items():
        try:
            kw = float(cfg.get(config) or 0)
        except (ValueError, TypeError):
            kw = 0
        counted = seconds[key + "_known"]
        energy = seconds[key] * kw / 3600 if counted and 0 < kw <= 30 else None
        heaters[key] = {"min": round(seconds[key] / 60, 1) if counted else None,
                        "coverage": round(100 * counted / span),
                        "kwh": round(energy, 3) if energy is not None else None,
                        "eur": round(energy * rate, 2) if energy is not None else None}
    for event in events:
        event["wh"] = round(event["wh"]) if event["covered"] == event["s"] else None
    return {"ts": start, "totals": totals, "coverage": coverage, "source": source, "calibrated": bool(k),
            "kwh": el, "eur": round(el * rate, 2) if el is not None else None, "heat_sources": sorted(heat_src),
            "split": {m: round(split[m] / 3600000, 3) if el is not None else None for m in MODES},
            "starts": runs if seconds["freq"] else None, "heaters": heaters,
            "defrost": events if seconds["defrost_known"] else None,
            "cop_coverage": round(100 * good_s / run_s) if run_s else None,
            "cop": round(thermal_kwh * 3600000 / paired_w, 2) if ok else None,
            "heat": round(thermal_kwh, 3) if good_s else None}


def points(tc, start, end):
    grouped = defaultdict(dict)
    names = {r[0] for r in diag.NUMERIC.values()} | set(diag.BINARY.values()) | set(SOURCES.values())
    names.update((S.get("tw1"), S.get("tw2"), stats.TC.get("flow"), "TČ • Tank"))
    sql = "SELECT ts,entity,value FROM samples WHERE ts BETWEEN ? AND ? AND entity IN (%s) ORDER BY ts"
    for ts, name, value in tc.execute(sql % ",".join("?" * len(names)), (start, end, *names)):
        if value is not None and math.isfinite(value):
            grouped[ts][name] = value
    for ts, row in grouped.items():
        p = diag.trend_point(row)
        for key, name in SOURCES.items():
            if name in row and 0 <= row[name] <= 50000:
                p[key] = row[name]
        if stats.TC.get("flow") in row:
            p["sensor"] = row[stats.TC["flow"]]
        yield ts, p


def savings(cfg):
    with closing(adb(cfg)) as c:
        st = abtest.load(c) or {}
    result = st.get("result") or {}
    if st.get("status") != "done" or result.get("uspora_pct") is None or result.get("neistota_pct") is None:
        return None
    return {"pct": result["uspora_pct"], "uncertainty": result["neistota_pct"],
            "noise": result.get("v_ramci_sumu"), "finished": st.get("finished")}


def report(cfg, now=None, days_ago=0):
    now = int(time.time()) if now is None else now
    day = datetime.date.fromtimestamp(now) - datetime.timedelta(days=days_ago)
    start, stop = stats._bounds(day)
    end = min(now, stop)
    k = flows = None
    try:
        with closing(stats._ro(stats._db_path(cfg))) as con:
            k, flows = stats.get_k(con), stats.get_flows(con)
    except sqlite3.Error:
        pass
    with closing(stats._tc(cfg)) as tc:
        out = summarize(cfg, points(tc, start, end), start, end, k, flows)
    out["savings"] = savings(cfg)
    return out
