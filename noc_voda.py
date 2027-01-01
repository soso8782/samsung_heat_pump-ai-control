"""Nočný posun vody len pri vypnutej izbovej regulácii. Vlastníctvo prežije reštart."""
import math
import utlm
from common import is_dry

KEY = "noc_voda"


def status(c):
    return utlm._jget(c, KEY, {}) or {}


def comfort_ok(cfg, c, now):
    s = status(c)
    since = s.get("started", s.get("ts")) if "applied" in s else None
    return bool(utlm.room_temps(cfg, now)) and utlm.rooms_guard(
        cfg, c, now, 0, night=not utlm.load_away(c), since=since)[0]


def tick(cfg, c, now, active):
    """True blokuje súbežné riadenie cez izbový cieľ. False ho prenechá firmvéru."""
    s = status(c)
    if not active and not s:
        return False
    if is_dry(cfg):
        return bool(active)
    ag = utlm._agent()

    def save(phase):
        s.update(phase=phase, ts=now)
        utlm._jset(c, KEY, s)

    try:
        mode = ag.esp_select_get(cfg, ag.SELECT_ENT)[0]
        if mode not in ("Vypnutá", "Posun krivky"):
            return True
        if mode == "Posun krivky":
            # Firmware owns the offset as soon as its control mode is enabled.
            if s:
                utlm._jset(c, KEY, None)
            return False
        if s.get("phase") in ("override", "paused"):
            if not active:
                utlm._jset(c, KEY, None)
            return bool(active)
        cur = float(ag._esp_val(cfg, "number", ag.WATER_OFFSET))
        if not math.isfinite(cur) or abs(cur) > 10:
            raise ValueError()
        if "applied" in s and abs(cur - s["applied"]) > 0.01:
            if active:
                save("override")
            else:
                utlm._jset(c, KEY, None)
            return bool(active)
        safe = ag._esp_val(cfg, "binary_sensor", ag.BEZPECNY_ENT)
        if safe is not False:
            return True
        if not active or not comfort_ok(cfg, c, now):
            if "applied" in s:
                ag.set_night_offset(cfg, s["base"])
            if active:
                if "applied" in s:
                    save("paused")
                elif s.get("phase") != "waiting":
                    save("waiting")
            else:
                utlm._jset(c, KEY, None)
            return bool(active)
        if "applied" in s:
            if s.get("phase") != "active":
                save("active")
            return True
        limit = abs(float(ag._esp_val(cfg, "number", ag.E_MAXN)))
        if not math.isfinite(limit) or not -2 <= cur <= 2 or cur*2 != round(cur*2):
            save("paused")
            return True
        target = max(cur - 1, -2.0, -math.floor(limit*2)/2)
        if target >= cur:
            save("paused")
            return True
        s.update(base=cur, applied=target, started=now)
        save("pending")
        ag.set_night_offset(cfg, target)
        save("active")
    except Exception as exc:
        s["error"] = type(exc).__name__
        save("error")
    return True
