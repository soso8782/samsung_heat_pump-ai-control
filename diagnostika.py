"""Read-only snapshot and 24-hour compressor history from the ESP collector."""

import sqlite3
import time

from common import S, tcq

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
    out = {"od": start, "do": now, "krok": BIN_S, "vzorka": None, "hodnoty": {}, "graf": {}}
    try:
        meta = tcq(cfg, "SELECT v FROM meta WHERE k='last_sample'")
        last = int(meta[0][0]) if meta else None
        if last is not None and 0 <= now - last < FRESH_S:
            out["vzorka"] = last
            readings = dict(tcq(cfg, "SELECT entity, value FROM samples WHERE ts=?", (last,)))
            for key, (name, low, high) in NUMERIC.items():
                value = readings.get(name)
                if _valid(value, low, high):
                    out["hodnoty"][key] = value
            for key, name in BINARY.items():
                value = readings.get(name)
                if value in (0, 1):
                    out["hodnoty"][key] = bool(value)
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
