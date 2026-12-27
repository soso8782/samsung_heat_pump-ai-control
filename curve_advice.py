"""Read-only heating-curve advice derived from hourly telemetry."""
import math
import os
import sqlite3


MIN_BUCKET = 8
MIN_FIT = 24
HOLDOUT_FRACTION = 0.20
HISTORY_DAYS = 60
MIN_COVERAGE = 45


def _finite(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _hourly(cfg):
    path = (cfg.get("STATS_DB") or "").strip() or os.path.join(os.path.dirname(__file__), "stats.db")
    uri = "file:%s?mode=ro" % path.replace("?", "%3f")
    con = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        cols = {r[1] for r in con.execute("PRAGMA table_info(hourly)")}
        required = {"ts", "vonku", "wl"}
        if not required.issubset(cols):
            return []
        optional = [c for c in ("tuv_min", "odmraz_min", "n") if c in cols]
        active = "kurenie_min" if "kurenie_min" in cols else "beh_min" if "beh_min" in cols else None
        select = ["ts", "vonku", "wl"] + optional
        if active:
            select.append("%s AS active_min" % active)
        newest = con.execute("SELECT max(ts) FROM hourly").fetchone()[0]
        if newest is None:
            return []
        cutoff = float(newest) - HISTORY_DAYS * 86400
        return [dict(zip(["ts", "vonku", "wl"] + optional + (["active_min"] if active else []), row))
                for row in con.execute("SELECT %s FROM hourly WHERE ts>=? ORDER BY ts" % ",".join(select), (cutoff,))]
    finally:
        con.close()


def _fit(rows):
    if len(rows) < MIN_FIT:
        return None
    mx = sum(x for x, _ in rows) / len(rows)
    my = sum(y for _, y in rows) / len(rows)
    den = sum((x - mx) ** 2 for x, _ in rows)
    if den < 1e-8:
        return None
    slope = sum((x - mx) * (y - my) for x, y in rows) / den
    return slope, my - slope * mx


def _evaluate(points):
    cut = max(MIN_FIT, int(len(points) * (1 - HOLDOUT_FRACTION)))
    if len(points) - cut < 4:
        return {"status": "insufficient_holdout", "status_en": "insufficient_holdout",
                "status_sk": "málo údajov na overenie", "sample_count": len(points), "coverage_pct": 0,
                "mae_c": None}
    fit = _fit(points[:cut])
    if fit is None:
        return {"status": "insufficient_training", "status_en": "insufficient_training",
                "status_sk": "málo údajov na učenie", "sample_count": len(points), "coverage_pct": 0,
                "mae_c": None}
    slope, intercept = fit
    errors = [abs(y - (slope * x + intercept)) for x, y in points[cut:]]
    return {"status": "evaluated", "status_en": "evaluated", "status_sk": "overené na odložených údajoch",
            "sample_count": len(points), "train_count": cut, "held_out_count": len(errors),
            "coverage_pct": round(100 * len(errors) / len(points), 1), "mae_c": round(sum(errors) / len(errors), 2)}


def _band(points, key_en, key_sk):
    fit = _fit(points)
    recommendation = None
    if fit:
        slope, intercept = fit
        low = min(x for x, _ in points)
        high = max(x for x, _ in points)
        temps = sorted({round(low, 1), round((low + high) / 2, 1), round(high, 1)})
        recommendation = {"slope_c_per_c": round(slope, 3), "intercept_c": round(intercept, 2),
                          "setpoints": [{"outdoor_c": t, "water_target_c": round(slope * t + intercept, 1)} for t in temps]}
    # Hourly rows contain the reference-room target (ciel) and the room
    # temperature, but observational data cannot establish a causal comfort
    # correction. Keep any adjusted curve withheld until that model is validated.
    return {"band": key_en, "label_en": key_en.capitalize(), "label_sk": key_sk,
            "sample_count": len(points), "status": "ready" if recommendation else "insufficient_history",
            "status_en": "ready" if recommendation else "insufficient_history",
            "status_sk": "odporúčanie dostupné" if recommendation else "málo histórie",
            "recommendation": recommendation, "observed_setpoints": recommendation.get("setpoints") if recommendation else None,
            "adjusted_setpoints": None, "adjustment_status": "withheld",
            "adjustment_status_en": "withheld_insufficient_causal_evidence",
            "adjustment_status_sk": "úprava zadržaná, chýba overený model pohodlia",
            "evaluation": {"baseline": _evaluate(points), "adjusted": {
                "status": "withheld", "status_en": "withheld_insufficient_causal_evidence",
                "status_sk": "neuplatňuje sa", "sample_count": 0, "coverage_pct": 0, "mae_c": None}}}


def report(cfg):
    """Return cautious cold/mild curve recommendations and chronological holdout metrics."""
    try:
        rows = _hourly(cfg or {})
    except (OSError, sqlite3.Error, TypeError, ValueError):
        rows = []
    clean = []
    excluded = {"dhw": 0, "defrost": 0, "invalid": 0}
    timed = [(row, _finite(row.get("ts"))) for row in rows]
    timed = [(row, ts) for row, ts in timed if ts is not None]
    newest = max((ts for _, ts in timed), default=None)
    cutoff = newest - HISTORY_DAYS * 86400 if newest is not None else None
    for row in rows:
        outdoor, target = _finite(row.get("vonku")), _finite(row.get("wl"))
        ts = _finite(row.get("ts"))
        if ts is None or cutoff is None or ts < cutoff:
            continue
        if outdoor is None or target is None:
            excluded["invalid"] += 1
            continue
        if (_finite(row.get("tuv_min")) or 0) > 0:
            excluded["dhw"] += 1
            continue
        if (_finite(row.get("odmraz_min")) or 0) > 0:
            excluded["defrost"] += 1
            continue
        sample_count = _finite(row.get("n"))
        if sample_count is not None and sample_count < MIN_COVERAGE:
            excluded["invalid"] += 1
            continue
        heating = _finite(row.get("active_min"))
        if heating is not None and heating <= 0:
            excluded["invalid"] += 1
            continue
        clean.append((outdoor, target))
    cold = [(x, y) for x, y in clean if x <= 0]
    mild = [(x, y) for x, y in clean if x > 0]
    return {"status": "ready" if len(clean) >= MIN_FIT else "insufficient_history",
            "status_en": "ready" if len(clean) >= MIN_FIT else "insufficient_history",
            "status_sk": "odporúčania dostupné" if len(clean) >= MIN_FIT else "málo histórie",
            "read_only": True, "sample_count": len(clean), "excluded": excluded,
            "history_days": HISTORY_DAYS, "minimum_minute_samples": MIN_COVERAGE,
            "room_adjustment_status": "withheld",
            "room_adjustment_status_en": "withheld_insufficient_causal_evidence",
            "room_adjustment_status_sk": "úprava podľa pohodlia zadržaná, chýba overený model",
            "bands": {"cold": _band(cold, "cold", "chladné počasie"),
                      "mild": _band(mild, "mild", "mierne počasie")},
            "caution_en": "Recommendations summarize observed targets. Review before changing the controller curve.",
            "caution_sk": "Odporúčania sumarizujú pozorované ciele. Pred zmenou krivky regulátora ich skontrolujte."}
