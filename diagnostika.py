"""Read-only snapshot and 24-hour compressor history from the ESP collector."""

import json
import sqlite3
import statistics
from collections import defaultdict
import time

from common import REF_ROOM, S, tcq
import profil

BIN_S = 300
FRESH_S = 180
CHART_KEYS = ("frekvencia", "povel", "ciel", "prud")

BINARY = {
    "kompresor": "Kompresor (NASA)",
    "obeh": "Obehové čerpadlo",
    "odmraz": "Odmrazovanie",
    "dohrev_kur": "Elektrický dohrev kúrenia (Backup heater)",
    "dohrev_tuv": "Elektrický dohrev TÚV (Booster heater)",
}
BINARY_NAMES = frozenset(BINARY.values())

# Limity odfiltrujú rezervované NASA hodnoty aj po prepočte jednotiek.
NUMERIC = {
    "frekvencia": (S.get("freq") or "Frekvencia kompresora", 0, 300),
    "povel": ("Povelová frekvencia kompresora", 0, 300),
    "ciel": ("Cieľová frekvencia kompresora", 0, 300),
    "prud": ("Prúd kompresora (CT1)", 0, 150),
    "pwm": (S.get("pwm") or "Otáčky obehového čerpadla (PWM)", 0, 100),
    "hodiny": ("Hodiny kompresora (NASA)", 0, 1000000),
    "faza": ("Fáza odmrazovania (NASA)", 0, 254),
    "ventilator1": ("Otáčky ventilátora", 0, 10000),
    "ventilator2": ("Otáčky druhého ventilátora", 0, 10000),
    "eev": ("Poloha hlavného expanzného ventilu", 0, 10000),
    "vysoky_tlak": ("Vysoký tlak", 0, 10000),
    "nizky_tlak": ("Nízky tlak", 0, 10000),
    "vytlak": ("Teplota výtlaku kompresora", -100, 200),
    "vymennik": ("Teplota vonkajšieho výmenníka", -100, 200),
    "prietok": ("Prietok vody (NASA)", 0, 100),
    "prikon_jednotky": ("Príkon vonkajšej jednotky (NASA)", 0, 50000),
    "spotreba_jednotky": ("Spotreba vonkajšej jednotky celkom (NASA)", 0, 1000000),
    "prikon_spolu": ("Príkon vonkajších modulov spolu (NASA)", 0, 50000),
    "spotreba_spolu": ("Spotreba vonkajších modulov celkom (NASA)", 0, 1000000),
    "tepelny_vykon": ("Tepelný výkon (NASA)", -32000, 32000),
    "vyrobene_teplo": ("Vyrobené teplo celkom (NASA)", 0, 1000000),
}


def _valid(value, low, high):
    return isinstance(value, (int, float)) and low <= value <= high


def read(cfg, now=None):
    now = int(time.time()) if now is None else int(now)
    start = now - now % BIN_S - 86400
    out = {"od": start, "do": now, "krok": BIN_S, "vzorka": None, "hodnoty": {}, "graf": {}, "quality": {}}
    try:
        meta = tcq(cfg, "SELECT v FROM meta WHERE k='last_sample'")
        last = int(meta[0][0]) if meta else None
        if last is not None and 0 <= now - last < FRESH_S:
            out["vzorka"] = last
            readings = dict(tcq(cfg, "SELECT entity, value FROM samples WHERE ts=?", (last,)))
            loop = {k: readings.get(S.get(k)) for k in ("tw1", "tw2", "vonku", "bojler")}
            loop.update(room=readings.get(S.get(REF_ROOM)), tank=readings.get("TČ • Tank"),
                        flow=readings.get(profil.device_entity("flow")))
            out["loop"] = {k: v for k, v in loop.items() if _valid(v, 0 if k == "flow" else -60, 100)}
            for key, (name, low, high) in NUMERIC.items():
                value = readings.get(name)
                if _valid(value, low, high):
                    out["hodnoty"][key] = value
            for key, name in BINARY.items():
                value = readings.get(name)
                if value in (0, 1):
                    out["hodnoty"][key] = bool(value)
        _quality(cfg, now, out)
        for key in CHART_KEYS:
            name, low, high = NUMERIC[key]
            out["graf"][key] = tcq(
                cfg, "SELECT ts/?*? AS b, round(avg(value), 2) FROM samples "
                     "WHERE ts>=? AND ts<=? AND entity=? AND value BETWEEN ? AND ? GROUP BY b ORDER BY b",
                (BIN_S, BIN_S, start, now, name, low, high),
            )
    except (sqlite3.Error, ValueError):
        # Pri prvej inštalácii môže byť databáza ešte nevytvorená.
        pass
    return out


def _quality(cfg, now, out):
    row = tcq(cfg, "SELECT v FROM meta WHERE k='freshness'")
    info = json.loads(row[0][0]) if row else {}
    names = {k: spec[0] for k, spec in NUMERIC.items()}
    names.update(BINARY)
    names.update({k: name for k, name in S.items() if name not in names.values()})
    for key, name in names.items():
        seen = info.get(name)
        if seen:
            ts, ttl, valid = seen
            age = now - ts
            state = "stale" if not 0 <= age < ttl else ("ok" if valid else "offline")
            if state == "ok" and (key in NUMERIC or key in BINARY) and key not in out["hodnoty"]:
                state = "offline"
        else:
            age = None
            state = "ok" if key in out["hodnoty"] else "unknown"
        if state != "ok":
            out["hodnoty"].pop(key, None)
        out["quality"][key] = {"name": name, "state": state, "age": age}
    for name, (ts, ttl, valid) in info.items():
        if name not in names.values():
            state = "stale" if not 0 <= now - ts < ttl else ("ok" if valid else "offline")
            out["quality"]["extra:" + name] = {"name": name, "state": state, "age": now - ts}


# Minimum absolute deviations before comparing to four median absolute deviations.
LIMITS = {"prud": 1.0, "vysoky_tlak": 250, "nizky_tlak": 100, "eev": 60,
          "ventilator1": 140, "ventilator2": 140, "vymennik": 5, "vytlak": 10,
          "prietok": 3, "odchylka": 5}


def trend_point(samples):
    import meranie
    d = {k: samples[n] for k, (n, lo, hi) in NUMERIC.items() if _valid(samples.get(n), lo, hi)}
    for k in ("vonku", "tw2", "tw1", "wl"):
        if S.get(k) in samples:
            d[k] = samples[S[k]]
    for k, name in (("wind", meranie.WIND), ("sun", meranie.SUN), ("tank", "TČ • Tank"), *BINARY.items()):
        if name in samples:
            d[k] = samples[name]
    if "ciel" in d and "frekvencia" in d:
        d["odchylka"] = abs(d["ciel"] - d["frekvencia"])
    return d


def trend_rows(cfg, now):
    try:
        return [(ts, json.loads(payload)) for ts, payload in tcq(cfg,
                "SELECT ts, payload FROM trend5 WHERE ts BETWEEN ? AND ? ORDER BY ts", (now - 60 * 86400, now))]
    except (sqlite3.Error, ValueError):
        return []


def compare(rows, now):
    """Match five-minute heating observations by air temperature and compressor speed.
    Require a month of history and sustained deviations in the last three days."""
    base, recent = defaultdict(list), defaultdict(list)
    days = set()
    for ts, p in rows:
        if p.get("tank") != 0 or p.get("odmraz") != 0 or p.get("frekvencia", 0) < 10 or "vonku" not in p:
            continue
        if p.get("dohrev_kur") or p.get("dohrev_tuv"):
            continue
        group = (round(p["vonku"] / 3), round(p["frekvencia"] / 10))
        if ts < now - 3 * 86400:
            days.add(ts // 86400)
            target = base
        else:
            target = recent
        for key in LIMITS:
            if key in p:
                target[key, group].append((ts, p[key]))
    result = {"days": len(days), "metrics": []}
    if len(days) < 30:
        return result
    for key, floor in LIMITS.items():
        pairs = []
        for (metric, group), current in recent.items():
            previous = base.get((metric, group), [])
            if metric != key or len(previous) < 36 or len({t // 86400 for t, _ in previous}) < 5:
                continue
            med = statistics.median(v for _, v in previous)
            mad = statistics.median(abs(v - med) for _, v in previous)
            threshold = max(floor, 4 * mad, abs(med) * 0.15)
            pairs.extend((ts, v, med, (v - med) / threshold) for ts, v in current)
        if len(pairs) < 24 or len({p[0] // 3600 for p in pairs}) < 3:
            continue
        high = sum(z >= 1 for *_, z in pairs)
        low = sum(z <= -1 for *_, z in pairs)
        result["metrics"].append({"key": key, "n": len(pairs),
                                  "base": round(statistics.median(r[2] for r in pairs), 1),
                                  "actual": round(statistics.median(r[1] for r in pairs), 1),
                                  "alert": max(high, low) >= len(pairs) * 0.7})
    return result


def tick(cfg, c, now, notify):
    import i18n
    from common import get_state, set_state
    if str(cfg.get("ZDRAVIE", "1")).lower() in ("0", "false", "off"):
        return
    if now - int(get_state(c, "nasa_trend_check", "0")) < 3600:
        return
    report = compare(trend_rows(cfg, now), now)
    set_state(c, "nasa_trend_check", str(now))
    alert = [m for m in report["metrics"] if m["alert"]]
    if not alert or now - int(get_state(c, "nasa_trend_msg", "0")) < 86400:
        return
    lang = i18n.home_lang(cfg)
    msg = ", ".join(i18n.tr("diag." + m["key"], lang) for m in alert)
    ok, _ = notify("zdravie", i18n.tr("diag.trends", lang), i18n.tr("diag.alert", lang, m=msg))
    if ok:
        set_state(c, "nasa_trend_msg", str(now))
