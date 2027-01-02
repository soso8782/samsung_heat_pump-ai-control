"""Ordered Home Assistant sensors. Only publish for an explicitly enabled reference room."""
import json
import math
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import ha_auth
import profil
from common import is_dry

FEED = "sensor.kurenie_m5stack_tc_profil_v1"
MAX_AGE = 3600
TEMPLATE = """{% set ns = namespace(rows=[]) %}
{% for s in expand(IDS) if s.attributes.device_class == 'temperature' %}
{% set ns.rows = ns.rows + [[s.entity_id, s.state, s.attributes.unit_of_measurement,
as_timestamp(s.last_reported | default(s.last_updated))]] %}
{% endfor %}{{ ns.rows | tojson }}"""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def post(cfg, path, body):
    url = cfg["HA_URL"].strip().rstrip("/")
    token = cfg["HA_TOKEN"].strip()
    if not url or not token:
        raise ValueError("HA")
    ha_auth.check(url, token)
    req = urllib.request.Request(url + "/api/" + path, json.dumps(body).encode(),
        {"Authorization": "Bearer " + token, "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(NoRedirect).open(req, timeout=6) as res:
            return json.loads(res.read(500000))
    except urllib.error.HTTPError as exc:
        if exc.code in (401, 403):
            ha_auth.failed(url, token)
        raise


def enabled(profile):
    return [r for r in profile['izby'] if r.get('ha_live') and r.get('ha')]


def read(cfg, rooms):
    ids = sorted({e for r in rooms for e in r['ha'] if re.fullmatch(r'sensor\.[a-z0-9_]+', e)})
    if not ids:
        return {}
    import z2m_link
    direct = z2m_link.snapshot(cfg)
    try:
        rows = post(cfg, "template", {"template": TEMPLATE.replace("IDS", json.dumps(ids))})
    except (OSError, ValueError, RuntimeError, KeyError):
        if not direct:
            raise
        rows = []
    # Keep configured sensor order. Direct samples override the HA copy of the same sensor.
    for eid in ids:
        row = direct.get(eid)
        if row and "temperature" in row["data"]:
            rows.append([eid, row["data"]["temperature"], "°C", row["ts"]])
    return choose(rooms, rows, time.time())


def choose(rooms, rows, now):
    valid = {}
    for key, raw, unit, stamp in rows:
        try:
            v = float(raw)
            if unit == '°F':
                v = (v - 32) / 1.8
            elif unit != '°C':
                continue
            if math.isfinite(v) and 5 <= v <= 35 and 0 <= now - float(stamp) < MAX_AGE:
                valid[key] = round(v, 2)
        except (ValueError, TypeError):
            continue
    selected = {}
    for r in rooms:
        for key in r['ha']:
            if key in valid:
                selected[r['kluc']] = (valid[key], key)
                break
    return selected


def publish(cfg, profile, selected):
    if is_dry(cfg):
        return
    ref = next((r for r in enabled(profile) if r.get('referencna')), None)
    if not ref or ref['kluc'] not in selected:
        return
    path = '/select/' + urllib.parse.quote('Riadiaca izba')
    with urllib.request.urlopen(cfg['ESP_URL'].rstrip('/') + path, timeout=3) as res:
        option = json.load(res)['state']
    matches = [r for r in profile['izby'] if option == r['nazov'] or option.startswith(r['nazov'] + ' (')]
    if matches != [ref] or '|' in option:
        return
    value, key = selected[ref['kluc']]
    packet = f'{int(time.time())}|{option}|{value:.2f}'
    delivered = False
    if cfg.get("DIRECT_ESP") == "1":
        url = cfg["ESP_URL"].rstrip("/") + "/text/Kurenie%20room%20feed/set?"
        req = urllib.request.Request(url + urllib.parse.urlencode({"value": packet}), data=b"")
        try:
            with urllib.request.build_opener(NoRedirect).open(req, timeout=3) as response:
                response.read(256)
                delivered = True
        except OSError:
            pass  # The HA copy remains available on older firmware.
    try:
        post(cfg, 'states/' + FEED, {'state': packet,
             'attributes': {'source': key, 'room': ref['kluc'], 'friendly_name': 'Kúrenie M5Stack profil'}})
    except (OSError, ValueError, RuntimeError, KeyError):
        if not delivered:
            raise


def overlay(rows, health, ts, profile, selected):
    for r in enabled(profile):
        if r.get('referencna') or r['kluc'] not in selected:
            continue  # The reference value must reflect the actual ESP controller.
        name = profil.live_name(r)
        rows[:] = [row for row in rows if row[1] != name]
        rows.append((ts, name, selected[r['kluc']][0]))
        health[name] = (ts, 150, True)
