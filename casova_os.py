"""Day-scoped read-only timeline data for the admin analysis view."""
import datetime
import sqlite3
import time

from common import S, adb, local_midnight, tcq


def _bounds(day):
    if day:
        d = datetime.date.fromisoformat(day)
        a = int(time.mktime((d.year,d.month,d.day,0,0,0,0,0,-1)))
    else:
        a = local_midnight()
    lt = time.localtime(a)
    nxt = datetime.date(lt.tm_year,lt.tm_mon,lt.tm_mday)+datetime.timedelta(days=1)
    return a, int(time.mktime((nxt.year,nxt.month,nxt.day,0,0,0,0,0,-1)))


def read(cfg, day=None):
    a,b = _bounds(day)
    entities = {"freq": S.get("freq"), "water_target": S.get("wl"), "water_actual": S.get("tw2"), "return": S.get("tw1"),
                "defrost": "Odmrazovanie"}
    entities = {k:v for k,v in entities.items() if v}
    rows = tcq(cfg,"SELECT ts,entity,value FROM samples WHERE ts>=? AND ts<? AND entity IN (%s) ORDER BY ts" % ",".join("?"*len(entities)),(a,b,*entities.values())) if entities else []
    series = {k:[] for k in entities}
    for ts,ent,val in rows:
        k=next((key for key,name in entities.items() if name==ent),None)
        if k is not None and val is not None: series[k].append([int(ts),val])
    events=[]
    try:
        # Thermostat and defrost transitions are sourced from the event log when present.
        for ts,ent,new in tcq(cfg,"SELECT ts,entity,new FROM events WHERE ts>=? AND ts<? ORDER BY ts",(a,b)):
            if ent in ("Termostat (požiadavka na teplo)","Odmrazovanie"):
                events.append({"ts":int(ts),"kind":"thermostat" if ent.startswith("Termostat") else "defrost","value":new})
    except sqlite3.Error:
        pass
    rad=adb(cfg)
    try:
        try: raw=rad.execute("SELECT ts,room,mode,goal,valve FROM rad_history WHERE ts>=? AND ts<? ORDER BY ts",(a,b)).fetchall()
        except sqlite3.Error: raw=[]
    finally: rad.close()
    changes=[]; previous={}
    for ts,room,mode,goal,valve in raw:
        sig=(mode,goal,valve)
        if previous.get(room)!=sig:
            changes.append({"ts":ts,"room":room,"mode":mode,"goal":goal,"valve":valve})
            previous[room]=sig
    cycles={"total":0,"defrost":0,"dhw":0,"normal":0,"short":0,"repeated":0,"unknown":0,"run":0,"coverage":0,"events":[]}
    try:
        import cykly
        cycles=cykly.breakdown(cfg,a,b)
    except (ImportError,sqlite3.Error,ValueError,TypeError): pass
    lt=time.localtime(a)
    return {"day":time.strftime("%Y-%m-%d",lt),"from":a,"to":b,"series":series,"radiators":changes,"events":events,"cycles":cycles}
