"""Read-only adapter between hourly statistics and the advisory simulation."""
import json
from pathlib import Path

import ha_cost
import optimizer
import stats
import tarifa
from common import REF_ROOM, ROOT


def valid(v, low, high):
    return type(v) in (float, int) and low <= v <= high


def history(rows):
    out = []
    for r in rows:
        if not (valid(r.get("n"), 45, 120) and valid(r.get(REF_ROOM), 5, 35)
                and valid(r.get("vonku"), -50, 50)):
            continue
        kw = stats._den(r)
        clean = (r.get("tuv_min") == 0 and r.get("odmraz_min") == 0
                 and valid(kw, 0, 40) and (r.get("beh_min") == 0 or (r.get("kurenie_min") or 0) > 0))
        out.append(dict(ts=r["ts"], room=r[REF_ROOM], outdoor=r["vonku"],
                        kw=kw if clean else None, cop=r.get("cop") if clean and valid(r.get("cop"), 1, 10) else None))
    return out


def price(cfg, ts):
    if tarifa.known(cfg):
        overlap = sum(max(0, min(b, ts + 3600) - max(a, ts)) for a, b in tarifa.vt_blocks(cfg, ts))
        cfg = dict(cfg, ENERGY_VT_SHARE=str(overlap / 3600))
    return ha_cost.tariff_at(cfg, ts)[0]


def plan(cfg, db, rows, now):
    start = now - now % 3600
    data = history(rows)
    if (len(data) < 49 or data[-1]["ts"] != start - 3600
            or not valid(rows[-1].get("ciel"), 10, 30)):
        return {"status": "history"}
    _, pairs = optimizer._training_pairs(data)
    if len(pairs) < 48 or sum(r["kw"] is not None and r["kw"] >= 0.1 for r in data) < 12:
        return {"status": "history"}
    try:
        extra = json.loads((Path(ROOT) / "plan_forecast.json").read_text(encoding="utf-8"))
    except FileNotFoundError:
        extra = {}
    except (OSError, ValueError):
        return {"status": "input"}
    if not isinstance(extra, dict):
        return {"status": "input"}
    slots = list(range(start, start + 24 * 3600, 3600))
    values = [extra.get(str(ts), {}) for ts in slots]
    if not all(isinstance(v, dict) for v in values):
        return {"status": "input"}
    weather = {}
    if any("outdoor" not in v for v in values):
        weather = dict(tarifa.forecast(cfg, db, now) or [])
    fc = []
    for ts, v in zip(slots, values):
        outdoor = v.get("outdoor", weather.get(ts))
        if not valid(outdoor, -50, 50):
            return {"status": "weather"}
        rate = v.get("price", price(cfg, ts))
        if not valid(rate, 0, 100):
            return {"status": "input"}
        fc.append(dict(outdoor=outdoor, price=rate))
    result = optimizer.simulate(data, fc, rows[-1]["ciel"])
    if result["status"] != "ok" or any(not valid(h["room"], 5, 35) for h in result["hours"]):
        return {"status": "history"}
    for ts, point, h in zip(slots, fc, result["hours"]):
        h.update(point, ts=ts)
    result["target"] = rows[-1]["ciel"]
    return result
