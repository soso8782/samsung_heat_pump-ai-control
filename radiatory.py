"""Read-only heating analysis. Only the local history and cached report are written."""
import datetime as dt
import json
import math
import re
import sqlite3
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from bisect import bisect_right
from collections import defaultdict
from contextlib import closing
from statistics import mean, median

import ha_auth
import profil
import stats
from common import ROOM_NAMES, S, adb, get_state, get_targets, load_cfg, set_state
from room_feed import NoRedirect, post

DAY = 86400
NAMES = {"chodba": "Chodba", **ROOM_NAMES}


def number(x, low, high):
    return x if type(x) in (float, int) and low <= x <= high else None


def entities(cfg):
    rooms = NAMES.keys() | set(profil.room_keys())
    names = {cfg.get("RADIATOR_" + key.upper(), "climate." + key + "_radiator"): key for key in sorted(rooms)}
    names[cfg.get("RADIATOR_WEATHER", "weather.domov")] = "_weather"
    return {e: k for e, k in names.items() if re.fullmatch(r"(climate|weather)\.[a-z0-9_]+", e)}


def fetch(cfg, start, end):
    url, token = cfg["HA_URL"].rstrip("/"), cfg["HA_TOKEN"]
    ha_auth.check(url, token)
    ids = entities(cfg)
    if not ids:
        return []
    def iso(t):
        return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))
    args = urllib.parse.urlencode(dict(end_time=iso(end), filter_entity_id=",".join(ids),
                                       significant_changes_only="0"))
    req = urllib.request.Request(url + "/api/history/period/" + iso(start) + "?" + args,
                                 headers={"Authorization": "Bearer " + token})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=20) as res:
            groups = json.loads(res.read(8000000))
    except urllib.error.HTTPError as e:
        if e.code in (401, 403):
            ha_auth.failed(url, token)
        raise
    rows = []
    for group in groups:
        for x in group:
            key = ids.get(x["entity_id"])
            if not key:
                continue
            stamp = dt.datetime.fromisoformat(x["last_updated"].replace("Z", "+00:00")).timestamp()
            a, mode = x["attributes"], x["state"]
            if mode in ("unknown", "unavailable"):
                mode, a = None, {}
            if key == "_weather":
                # HA inserts the state at the query boundary even when no update arrived.
                if stamp == start:
                    continue
                rows.append((stamp, key, None, None, None, number(a.get("humidity"), 0, 100)))
                continue
            temp = number(a.get("temperature"), 4, 95)
            if temp is not None and a.get("temperature_unit") == "°F":
                temp = round((temp - 32) / 1.8, 2)
            opening = next((number(a[k], 0, 100) for k in ("valve_position", "valve_opening_degree",
                            "position_percent") if k in a), None)
            rows.append((stamp, key, mode if mode in ("heat","auto","off") else None,
                         number(temp, 4, 40), opening, None))
    return rows


def sync(cfg, c, now):
    c.execute("CREATE TABLE IF NOT EXISTS rad_history(ts REAL,room TEXT,mode TEXT,goal REAL,valve REAL,rh REAL,PRIMARY KEY(room,ts))")
    old = int(get_state(c, "rad_sync", "0"))
    start = max(now-7*DAY, old-120)
    rows = fetch(cfg, start, now)
    if not rows:
        raise ValueError("HA history empty")
    with c:
        # Keep previous evidence until a complete request succeeds.
        c.executemany("INSERT OR REPLACE INTO rad_history VALUES(?,?,?,?,?,?)", rows)
        c.execute("DELETE FROM rad_history WHERE ts<?", (now-16*DAY,))
        c.execute("INSERT OR REPLACE INTO state VALUES('rad_sync',?)", (str(now),))


def frost(coil, outdoor, rh):
    if coil is None or outdoor is None or not rh or not -50 <= outdoor <= 50 or not -60 <= coil <= 60:
        return "missing"
    g = math.log(rh/100) + 17.62*outdoor/(243.12+outdoor)
    dew = 243.12*g/(17.62-g)
    if coil >= 0:
        return "low"
    return "high" if coil <= dew else ("medium" if coil <= dew+2 else "low")


def outlook(data, now, rh):
    """15-minute trend extrapolation only under sustained space heating."""
    if not data or now-max(data)>180 or not rh:
        return "missing"
    end = max(data)
    blocks = [[],[],[]]
    for i in range(15):
        row = data.get(end-i*60, {})
        if (row.get("ice") != 0 or row.get("tank") != 0 or not (row.get("hz") or 0)>0
                or number(row.get("coil"),-60,60) is None or number(row.get("out"),-50,50) is None):
            return "missing"
        blocks[i//5].append(row)
    def project(k):
        recent = median(row[k] for row in blocks[0])
        earlier = median(row[k] for row in blocks[-1])
        return recent + max(-2, min(2, 1.5*(recent-earlier)))
    return frost(project("coil"),project("out"),rh)


def starts(data, a, b):
    """Classify observed off-to-on transitions without bridging missing minutes."""
    out = dict(defrosts=0, after=0, short=0, other=0, stops=[], ice=[])
    for t in range(a, b, 60):
        cur, prev = data.get(t, {}), data.get(t-60, {})
        if cur.get("ice") == 1 and prev.get("ice") == 0:
            out["ice"].append(t)
            out["defrosts"] += 1
        if prev.get("hz") != 0 or not (cur.get("hz") or 0) > 0:
            continue
        back = [data.get(t-60*i, {}) for i in range(0, 7)]
        if any(r.get("ice") == 1 for r in back):
            out["after"] += 1
        elif (all(r.get("ice") == 0 and r.get("tank") == 0 for r in back)
              and any((r.get("hz") or 0) > 0 for r in back[2:])):
            out["short"] += 1
            out["stops"].append(t)
        else:
            out["other"] += 1
    return out


def avg(values):
    v = [x for x in values if x is not None]
    return round(mean(v), 2) if v else None


def metrics(data, hours, a, b):
    rows = [data.get(t, {}) for t in range(a, b, 60)]
    valid = [r for r in rows if r.get("hz") is not None and r.get("ice") is not None]
    if len(valid) < len(rows)*0.9:
        return None
    run = [r for r in valid if r["hz"] > 0 and r["ice"] == 0 and r.get("tank") == 0]
    m = starts(data, a, b)
    m.update(outdoor=avg(r.get("out") for r in valid), minutes=sum(r["ice"] for r in valid),
             flow=avg(r.get("flow") for r in run if stats.flow_ok(r.get("flow"))),
             dt=avg(r["hot"]-r["cold"] for r in run if "hot" in r and "cold" in r),
             run=sum(r["hz"] > 0 for r in valid), energy=None, cop=None)
    h = [hours.get(t) for t in range(a, b, 3600)]
    if h and all(x and x[0] is not None and x[1] is not None for x in h):
        energy = sum(x[0] for x in h)
        m.update(energy=round(energy,2), cop=round(sum(x[1] for x in h)/energy,2) if energy > 0 else None)
    return m


def readings(cfg, a, b):
    ids = {S.get("freq"): "hz", "Odmrazovanie":"ice", "TČ • Tank":"tank", S.get("vonku"):"out",
           "Teplota vonkajšieho výmenníka":"coil", S.get("tw1"):"cold", S.get("tw2"):"hot",
           profil.device_entity("flow") or "Prietok vody (NASA)":"flow"}
    ids.update({S[k]:k for k in NAMES if S.get(k)})
    ids.pop(None, None)
    data = defaultdict(dict)
    sql = "SELECT ts,entity,value FROM samples WHERE ts>=? AND ts<? AND value IS NOT NULL AND entity IN (%s)"
    with closing(sqlite3.connect("file:%s?mode=ro" % cfg["TC_DB"], uri=True, timeout=4)) as db:
        for t, name, value in db.execute(sql % ",".join("?"*len(ids)), (a-360, b, *ids)):
            if math.isfinite(value):
                data[t][ids[name]] = value
    return data


def learn(nights, k, minimum):
    if not nights or nights[0]["outdoor"] is None or minimum is None:
        return None
    groups = defaultdict(list)
    for n in nights:
        obs = n["rooms"].get(k)
        if obs and obs["goal"] is not None and n["outdoor"] is not None and abs(n["outdoor"]-nights[0]["outdoor"]) <= 2:
            groups[obs["goal"]].append(obs["comfort"])
    if len(groups) < 2:
        return None  # one fixed setpoint gives no basis for comparing settings
    options = [(g, len(scores), round(mean(scores))) for g,scores in groups.items()
               if len(scores) >= 3 and min(scores) >= 90 and g >= minimum]
    return min(options) if options else None


def report(cfg, c, now):
    history = defaultdict(list)
    for row in c.execute("SELECT ts,room,mode,goal,valve,rh FROM rad_history ORDER BY ts"):
        history[row[1]].append(row)
    day = dt.datetime.fromtimestamp(now)
    last = day.date() if day.hour >= 7 else day.date()-dt.timedelta(days=1)
    def bounds(date):
        return tuple(int(dt.datetime.combine(date,dt.time(h)).timestamp()) for h in (7,22))
    a = bounds(last-dt.timedelta(days=14))[1]
    data = readings(cfg, a, now+1)
    hours = {}
    try:
        with closing(stats._ro(stats._db_path(cfg))) as db:
            hours = {t:(e,q) for t,e,q in db.execute(
                "SELECT ts,coalesce(kwh_cal,kwh),q_kwh FROM hourly WHERE ts>=? AND n>=45", (a,))}
    except sqlite3.Error:
        pass
    targets = get_targets(c)
    rooms, changes, nights = [], [], []
    for i in range(14):
        date = last-dt.timedelta(days=i)
        start, end = bounds(date-dt.timedelta(days=1))[1], bounds(date)[0]
        m = metrics(data,hours,start,end)
        if not m:
            continue
        m.update(date=date.isoformat(), rooms={}, start=start,end=end)
        nights.append(m)
    for k,name in NAMES.items():
        series = history[k]
        if not series:
            continue
        times = [r[0] for r in series]
        for prev, r in zip(series,series[1:]):
            if r[0] < now-7*DAY or not prev[2] or not r[2] or prev[2:4] == r[2:4]:
                continue
            changes.append(dict(ts=int(r[0]),name=name,old=prev[3],new=r[3],beforeMode=prev[2],mode=r[2]))
        minimum = targets.get(k,{}).get("min")
        for n in nights:
            goals, temps = [], []
            for t in range(n["start"],n["end"],60):
                j = bisect_right(times,t)-1
                temp = data.get(t,{}).get(k)
                if j>=0 and series[j][2] in ("heat","auto") and series[j][3] is not None and number(temp,5,35) is not None:
                    goals.append(series[j][3])
                    temps.append(temp)
            if len(temps) < (n["end"]-n["start"])/60*0.9 or minimum is None:
                continue
            goal = median(goals)
            stable = goals.count(goal) >= len(goals)*0.8
            n["rooms"][k] = dict(goal=goal if stable else None, comfort=100*sum(x>=minimum for x in temps)/len(temps))
        last_room = nights[0]["rooms"].get(k) if nights else None
        rooms.append(dict(key=k,name=name,minimum=minimum,
                          comfort=round(last_room["comfort"]) if last_room else None,
                          learned=learn(nights,k,minimum) if minimum is not None else None))
    changes.sort(key=lambda r:r["ts"], reverse=True)
    for event in changes[:30]:
        t = event["ts"]//3600*3600
        event["overlap"] = any(other is not event and t-3600 <= other["ts"] < t+7200 for other in changes)
        event["before"] = metrics(data,hours,t-3600,t)
        event["after"] = metrics(data,hours,t+3600,t+7200) if t+7200 <= now else None
    return dict(nights=nights,rooms=rooms,changes=changes[:30],ts=now)


def current(cfg):
    """Read current states separately. Recorder timestamps describe changes, not availability."""
    ids = entities(cfg)
    template = """{% set ns = namespace(rows=[]) %}
{% for s in expand(IDS) %}
{% set ns.rows = ns.rows + [[s.entity_id,s.state,s.attributes.temperature | default(none),
s.attributes.temperature_unit | default(none),s.attributes.valve_position | default(none),
s.attributes.valve_opening_degree | default(none),s.attributes.position_percent | default(none),
s.attributes.humidity | default(none),as_timestamp(s.last_reported | default(s.last_updated))]] %}
{% endfor %}{{ ns.rows | tojson }}"""
    raw = post(cfg, "template", {"template":template.replace("IDS", json.dumps(list(ids)))})
    values = {}
    for e,mode,temp,unit,v1,v2,v3,rh,ts in raw:
        if e not in ids or mode in ("unknown","unavailable"):
            continue
        if ids[e]=="_weather":
            if 0 <= time.time()-ts < 3600:
                values["_weather"] = number(rh,0,100)
        else:
            if unit == "°F" and number(temp,4,110) is not None:
                temp = round((temp-32)/1.8,2)
            valve = next((v for v in (v1,v2,v3) if number(v,0,100) is not None), None)
            values[ids[e]] = dict(mode=mode if mode in ("heat","auto","off") else None,
                                 goal=number(temp,4,40),valve=valve)
    return values


def refresh(cfg, c, now):
    sync(cfg,c,now)
    previous = json.loads(get_state(c,"rad_report","{}"))
    if now-previous.get("ts",0) >= 900 or previous.get("hour") != now//3600:
        previous = report(cfg,c,now)
        previous["hour"] = now//3600
        set_state(c,"rad_report",json.dumps(previous,ensure_ascii=False,allow_nan=False))
    current_states = current(cfg)
    data = readings(cfg,now-1200,now+1)
    row = data[max(data)] if data and max(data)>=now-180 else {}
    humidity = current_states.pop("_weather", None)
    live = dict(ts=now,coil=row.get("coil"),outdoor=row.get("out"),rh=humidity,
                risk=frost(row.get("coil"),row.get("out"),humidity),forecast=outlook(data,now,humidity),rooms=current_states)
    for k, room in current_states.items():
        room["temp"] = number(row.get(k), 5, 35)
    set_state(c,"rad_live",json.dumps(live,allow_nan=False))


def status(c, now):
    out = json.loads(get_state(c,"rad_report","{}"))
    live = json.loads(get_state(c,"rad_live","{}"))
    out["live"] = live if 0 <= now-live.get("ts",0) < 600 else {}
    for r in out.get("rooms",[]):
        r.update(mode=None,goal=None,valve=None,temp=None)
        r.update(out["live"].get("rooms",{}).get(r.pop("key"),{}))
    return out


def loop():
    while True:
        try:
            cfg = load_cfg()
            if cfg.get("HA_URL") and cfg.get("HA_TOKEN") and cfg.get("RADIATOR_TRACK","1") == "1":
                with closing(adb(cfg)) as c:
                    refresh(cfg,c,int(time.time()))
        except Exception:
            traceback.print_exc()
        time.sleep(120)


def prompt(c, now, lang):
    """Only numeric observations and configured room keys, never remote free text."""
    info = status(c, now)
    live = info.get("live")
    if not live:
        return ""
    detail = dict(risk=live["risk"], risk15=live.get("forecast"), humidity=live["rh"], coil=live["coil"], rooms=live["rooms"])
    detail["changes_6h"] = [{k:e[k] for k in ("name","old","new","mode","ts")}
                            for e in info.get("changes",[]) if 0 <= now-e["ts"] <= 21600][:8]
    if info.get("nights"):
        n = info["nights"][0]
        detail["night"] = {k:n[k] for k in ("date","defrosts","after","short","other","flow","dt","cop")}
    intro = ("Radiators, icing risk and starts after defrost / short stops / other. Missing valve position is unknown. "
             "A setpoint does not establish flow or causation." if lang=="en" else
             "Radiátory, riziko námrazy a štarty po odmrazení / krátkej pauze / ostatné. Chýbajúca poloha ventilu je neznáma. "
             "Z nastavenia hlavice nemožno určiť prietok ani príčinu zmeny.")
    return intro + "\n" + json.dumps(detail,ensure_ascii=False)
