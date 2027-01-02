"""Optional direct heating path. Bind once using HA registry IDs, never guess a write topic."""
from contextlib import closing
import datetime
import json
import re
import socket
import sqlite3
import time
import uuid

import common
import contacts_mqtt as mqtt

BINDINGS = "z2m_bindings"
SETPOINTS = ("occupied_heating_setpoint", "current_heating_setpoint")
MAX_AGE = 3600
VALVE_MAX_AGE = 3 * 3600  # Some battery TRVs report less than once an hour.


def enabled(cfg):
    return cfg.get("DIRECT_Z2M") == "1" and bool(cfg.get("MQTT_HOST"))


def base(cfg):
    return (cfg.get("MQTT_BASE") or "zigbee2mqtt").strip().strip("/")


def broker(cfg):
    return [cfg.get("MQTT_HOST"), int(cfg.get("MQTT_PORT") or 1883), base(cfg)]


def connect(cfg):
    host, port, _ = broker(cfg)
    sock = socket.create_connection((host, port), timeout=3)
    try:
        sock.sendall(mqtt.build_connect("heat-" + uuid.uuid4().hex[:15], cfg.get("MQTT_USER",""),cfg.get("MQTT_PASS","")))
        t, _, msg = mqtt.read_packet(sock)
        if t != 2 or len(msg) != 2 or msg[1]:
            raise OSError("MQTT unavailable")
        return sock
    except Exception:
        sock.close()
        raise


def devices(sock, cfg):
    topic = base(cfg) + "/bridge/devices"
    sock.sendall(mqtt.build_subscribe(1, topic))
    for _ in range(3):
        t, flags, msg = mqtt.read_packet(sock)
        if t == 3:
            name, raw, _ = mqtt.parse_publish(flags, msg)
            if name == topic:
                return json.loads(raw)
    raise OSError("Missing Zigbee2MQTT inventory")


def match(rows, catalog):
    result = {}
    for d in catalog:
        name, ieee = d.get("friendly_name"), d.get("ieee_address")
        if (d.get("disabled") or not name or any(ch in name for ch in "/+#\0") or name == "bridge"
                or not re.fullmatch("0x[0-9a-f]{16}", ieee or "")):
            continue
        props = {}
        for feature in (d.get("definition") or {}).get("exposes", []):
            for f in feature.get("features", [feature]):
                if f.get("property"):
                    props[f["property"]] = f
        for eid, ident in rows:
            if ident != "zigbee2mqtt_" + ieee:
                continue
            field = next((p for p in SETPOINTS if props.get(p, {}).get("access",0) & 2), None)
            if eid.startswith("climate.") and field and "system_mode" in props:
                allowed = {k: {s:f[s] for s in ("value_on","value_off","values","value_min","value_max") if s in f}
                           for k,f in props.items() if f.get("access",0) & 2 and k in
                           (field,"system_mode","preset","window_detection","valve_detection","child_lock",
                            "schedule","schedule_settings","sensor","external_temperature_input","away_preset_temperature")}
            elif (eid.startswith("sensor.") and "temperature" in props or
                  eid.startswith("binary_sensor.") and "contact" in props):
                allowed = {}
            else:
                continue
            if name in result or any(r["entity"] == eid for r in result.values()):
                raise ValueError("Ambiguous Zigbee2MQTT device")
            result[name] = dict(entity=eid, ieee=ieee, target=field, controls=allowed)
    return result


def bind(cfg):
    """Run on setup or after pairing new devices. Do not replace mappings on an outage."""
    import profil, room_feed, valves
    with closing(common.adb(cfg)) as c:
        ids = [r[0] for r in c.execute("SELECT entity_id FROM contacts WHERE enabled=1")]
        ids += [e for r in room_feed.enabled(profil.load()) for e in r['ha']
                if re.fullmatch(r"sensor\.[a-z0-9_]+", e) and e.endswith("_temperature")]
        ids += list(valves.ha_inventory(cfg))
        ids = sorted({e for e in ids if re.fullmatch(r"(climate|sensor|binary_sensor)\.[a-z0-9_]+", e)})
        template = """{% set ns=namespace(data=[]) %}{% for s in expand(IDS) %}
        {% for integration,id in device_attr(s.entity_id,'identifiers') or [] if integration=='mqtt' %}
        {% set ns.data=ns.data+[[s.entity_id,id]] %}{% endfor %}{% endfor %}{{ns.data|tojson}}"""
        rows = room_feed.post(cfg,"template",{"template":template.replace("IDS",json.dumps(ids))})
        with connect(cfg) as sock:
            mapping = match(rows, devices(sock,cfg))
        if not mapping:
            raise ValueError("No matching Zigbee2MQTT devices")
        previous = bindings(cfg,c)
        if {v["ieee"] for v in previous.values()} - {v["ieee"] for v in mapping.values()}:
            raise ValueError("Incomplete inventory, preserving existing bindings")
        common.set_state(c,BINDINGS,json.dumps(dict(broker=broker(cfg),devices=mapping)))
        return sorted(v["entity"] for v in mapping.values())


def bindings(cfg,c):
    data=json.loads(common.get_state(c,BINDINGS,"{}"))
    return data["devices"] if data.get("broker")==broker(cfg) else {}


def stamp(data, retained, now, max_age=MAX_AGE):
    raw=data.get("last_seen")
    if raw is None:
        return None if retained else now
    try:
        if isinstance(raw,str) and not raw.isdigit():
            ts=datetime.datetime.fromisoformat(raw.replace("Z","+00:00")).timestamp()
        else:
            ts=float(raw)
            if ts>1e11:
                ts/=1000
        return min(now,ts) if -30 <= now-ts < max_age else None
    except (ValueError,TypeError,OverflowError):
        return None


def ingest(c, mapping, name, payload, retained, now):
    row=mapping.get(name)
    if not row:
        return
    data=json.loads(payload)
    if not isinstance(data,dict):
        return
    ts=stamp(data,retained,now,VALVE_MAX_AGE if row["target"] else MAX_AGE)
    if ts is None:
        return
    eid=row["entity"]
    if eid.startswith('binary_sensor.'):
        return eid if type(data.get("contact")) is bool and not retained else None
    key="z2m:"+eid
    old=json.loads(common.get_state(c,key,"{}"))
    if old.get('ts',0)>ts:
        return
    if row["target"]:
        if not valid_target(data.get(row["target"])) or data.get("system_mode") not in ("heat","auto","off"):
            return
        fields={k:data[k] for k in (*row['controls'],"local_temperature","battery","running_state") if k in data}
    else:
        if not valid_target(data.get("temperature")):
            return
        fields={"temperature":data["temperature"]}
    common.set_state(c,key,json.dumps(dict(ts=ts,ieee=row["ieee"],data=fields)))


def valid_target(v):
    return type(v) in (float,int) and 5<=v<=35


def snapshot(cfg):
    if not enabled(cfg):
        return {}
    result={}
    try:
        with closing(sqlite3.connect("file:"+cfg["AGENT_DB"]+"?mode=ro",uri=True,timeout=1)) as c:
            for name,row in bindings(cfg,c).items():
                eid=row['entity']
                obj=json.loads(common.get_state(c,"z2m:"+eid,"{}"))
                ttl=VALVE_MAX_AGE if row["target"] else MAX_AGE
                fresh=(obj.get('ieee')==row['ieee'] and 0<=time.time()-obj.get('ts',0)<ttl
                       and common.get_state(c,"mqtt_connected","0")=="1")
                result[eid]=dict(row,name=name,ts=obj.get("ts"),data=obj["data"] if fresh else {})
    except (sqlite3.Error,ValueError,KeyError,TypeError):
        return {}
    return result


def valve(cfg,entity):
    row=snapshot(cfg).get(entity)
    if row and row["target"] and row["data"]:
        d=row["data"]
        return float(d[row["target"]]),d["system_mode"]


def command(cfg,entity,field,value):
    """Publish once. Never send a second command via HA after an uncertain MQTT write."""
    if not enabled(cfg) or common.is_dry(cfg):
        return False
    row=snapshot(cfg).get(entity)
    if not row or not row["target"] or not row["data"]:
        return False
    key={"temperature":row["target"],"mode":"system_mode"}.get(field,field)
    spec=row['controls'].get(key)
    if spec is None:
        return False
    if "value_on" in spec:
        if value not in ("on","off"):
            raise ValueError("Invalid switch")
        value=spec["value_"+value]
    elif "values" in spec:
        if value not in spec["values"]:
            return False
    elif "value_min" in spec:
        if type(value) not in (int,float) or not spec["value_min"]<=value<=spec["value_max"]:
            raise ValueError("Invalid value")
    elif key!="schedule_settings" or not isinstance(value,str):
        return False
    sent=False
    try:
        with connect(cfg) as sock:
            inventory=devices(sock,cfg)
            targets=[x for x in inventory if x.get("friendly_name")==row["name"]]
            if len(targets)!=1 or targets[0].get('ieee_address')!=row['ieee'] or targets[0].get('disabled'):
                raise ValueError("Zigbee device mapping changed")
            topic=base(cfg)+"/"+row["name"]
            packet=mqtt._str(topic+"/set")+b"\x00\x02"+json.dumps({key:value},allow_nan=False).encode()
            sent=True
            sock.sendall(b"\x32"+mqtt._enc_len(len(packet))+packet)
            t,_,ack=mqtt.read_packet(sock)
            if t!=4 or ack!=b"\x00\x02":
                raise OSError("MQTT command not acknowledged")
            return True
    except OSError:
        if sent:
            raise
        return False


if __name__=="__main__":
    print("\n".join(bind(common.load_cfg())))
