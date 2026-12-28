"""Observational short-cycle risk signals from minute heat-pump telemetry.

This module is read-only. Signals use samples at or before their timestamp. The
future window is consulted only to score historical outcomes.
"""
import bisect
import math

import cykly
import stats

HORIZON_S = 30 * 60
TARGET_MARGIN_C = 1.5
_COOL_STATES = {"off", "false", "0", "idle", "no", "heat_off"}
_HEAT_STATES = {"on", "true", "1", "heat", "heating", "heat_on"}


def _thermostat_demand(value):
    if value is None:
        return None
    s = str(value).strip().lower()
    if s in _COOL_STATES:
        return False
    if s in _HEAT_STATES:
        return True
    return None


def _signal(ts, freq, tw2, wl, thermostat, *, margin=TARGET_MARGIN_C, require_demand_off=False):
    """Return a signal feature dict for an at-risk minute, or None."""
    if freq is None or freq <= 0 or tw2 is None or wl is None:
        return None
    offset = wl - tw2
    demand = _thermostat_demand(thermostat)
    # Near the water target while running is directly observable. If a parsed
    # thermostat says heat is still demanded, suppress the signal. Unknown
    # thermostat states remain usable and are exposed in the output.
    if offset > margin or demand is True or (require_demand_off and demand is not False):
        return None
    return {"ts": int(ts), "water_offset_c": round(offset, 2),
            "thermostat_demand": demand, "freq": float(freq)}


def report(cfg, a, b, *, margin=TARGET_MARGIN_C, require_demand_off=False,
           require_approaching=False, approach_window_s=300, approach_drop_c=0.2,
           require_recent_demand_off=False, demand_transition_window_s=900):
    """Evaluate target-proximity signals against short restarts in [a, b).

    Returns JSON-safe counts, minute coverage, timestamped signals, hits,
    false positives, and lead times. A signal is scored as a hit when an
    eligible short/repeated restart follows within 30 minutes.
    """
    a, b = int(a), int(b)
    empty = {"from": a, "to": b, "horizon_seconds": HORIZON_S,
             "coverage": {"minutes": 0, "eligible_minutes": 0, "fraction": 0.0,
                          "target_minutes": 0, "thermostat_minutes": 0},
             "signals": [], "hits": [], "false_positives": [], "pending": [], "lead_time_seconds": [],
             "evaluation": {"signals": 0, "hits": 0, "false_positives": 0, "pending": 0, "hit_rate": None,
                            "detected_restarts": 0, "missed_restarts": 0, "recall": None}}
    if b <= a or not stats.TC.get("freq"):
        return empty
    tc = stats._tc(cfg)
    try:
        keys = {k: stats.TC.get(k) for k in ("freq", "tw2", "wl")}
        needed = {k: v for k, v in keys.items() if v}
        rows = tc.execute(
            "SELECT ts, entity, value FROM samples WHERE entity IN (%s) AND ts>=? AND ts<? "
            "AND value IS NOT NULL ORDER BY ts, entity" % ",".join("?" * len(needed)),
            (*needed.values(), a - (approach_window_s if require_approaching else 0), b + HORIZON_S + 1)).fetchall()
        by_ts = {}
        reverse = {v: k for k, v in needed.items()}
        for ts, ent, value in rows:
            value = float(value)
            if math.isfinite(value):
                by_ts.setdefault(int(ts), {})[reverse[ent]] = value
        thermostat_events = []
        if stats.THERMOSTAT:
            prior = tc.execute("SELECT ts, new FROM events WHERE entity=? AND ts<? ORDER BY ts DESC LIMIT 1",
                               (stats.THERMOSTAT, a - demand_transition_window_s)).fetchone()
            thermostat_events = ([(int(prior[0]), prior[1])] if prior else []) + [
                (int(t), n) for t, n in tc.execute(
                    "SELECT ts, new FROM events WHERE entity=? AND ts>=? AND ts<? ORDER BY ts",
                    (stats.THERMOSTAT, a - demand_transition_window_s, b))]
        # Last known thermostat state as-of each minute, without future reads.
        tss = [x[0] for x in thermostat_events]
        tvals = [x[1] for x in thermostat_events]
        demand_off_transitions = []
        previous_demand = None
        for event_ts, value in thermostat_events:
            current_demand = _thermostat_demand(value)
            if previous_demand is True and current_demand is False:
                demand_off_transitions.append(event_ts)
            if current_demand is not None:
                previous_demand = current_demand
        raw_sig = []
        valve, defrost = stats._tracks(tc, a, b)
        coverage = 0
        eligible = 0
        target_minutes = 0
        thermostat_minutes = 0
        for ts in sorted(t for t in by_ts if a <= t < b):
            r = by_ts[ts]
            coverage += 1
            if not all(k in r for k in ("freq", "tw2", "wl")):
                continue
            eligible += 1
            state = tvals[bisect.bisect_right(tss, ts) - 1] if tss and bisect.bisect_right(tss, ts) else None
            demand = _thermostat_demand(state)
            if demand is not None:
                thermostat_minutes += 1
            if defrost.at(ts) is True or valve.at(ts) == "tank":
                continue
            s = _signal(ts, r["freq"], r["tw2"], r["wl"], state,
                        margin=margin, require_demand_off=require_demand_off)
            if s and require_recent_demand_off:
                i = bisect.bisect_right(demand_off_transitions, ts) - 1
                if i < 0 or ts - demand_off_transitions[i] > demand_transition_window_s:
                    s = None
            if s and require_approaching:
                prior = by_ts.get(ts - approach_window_s)
                if (not prior or not all(k in prior for k in ("tw2", "wl")) or
                        (prior["wl"] - prior["tw2"]) - (r["wl"] - r["tw2"]) < approach_drop_c):
                    s = None
            if s:
                raw_sig.append(s)
                target_minutes += 1
    finally:
        tc.close()

    cycles = cykly.breakdown(cfg, a, b + HORIZON_S + 1)
    starts = [e["ts"] for e in cycles["events"] if e["kind"] in ("short", "repeated")]
    # One signal per contiguous 10-minute target-proximity episode. The signal
    # time is the first qualifying sample, preserving its actual lead time.
    signals = []
    previous = None
    for signal in raw_sig:
        if previous is None or signal["ts"] - previous > 10 * 60:
            signals.append(signal)
        previous = signal["ts"]
    hits, fps, pending, leads = [], [], [], []
    freq_times = {t for t, vals in by_ts.items() if "freq" in vals}
    for s in signals:
        end = s["ts"] + HORIZON_S
        complete = all(t in freq_times for t in range(s["ts"] + 60, end + 1, 60))
        item = dict(s)
        if not complete:
            item["outcome"] = "pending"
            pending.append(item)
            continue
        future = next((t for t in starts if s["ts"] < t <= end), None)
        if future is None:
            item["outcome"] = "false_positive"
            fps.append(item)
        else:
            lead = future - s["ts"]
            item.update({"outcome": "hit", "restart_ts": future, "lead_time_seconds": lead})
            hits.append(item)
            leads.append(lead)
    observed_restarts = set()
    for signal in signals:
        i = bisect.bisect_right(starts, signal["ts"])
        if i < len(starts) and starts[i] <= signal["ts"] + HORIZON_S:
            observed_restarts.add(starts[i])
    evaluable_restarts = [
        ts for ts in starts if a + HORIZON_S <= ts < b
        and all(
            all(key in by_ts.get(minute, {}) for key in ("freq", "tw2", "wl"))
            for minute in range(ts - HORIZON_S, ts, 60)
        )
    ]
    detected = sum(ts in observed_restarts for ts in evaluable_restarts)
    missed = len(evaluable_restarts) - detected
    minutes = coverage
    return {"from": a, "to": b, "horizon_seconds": HORIZON_S,
            "coverage": {"minutes": minutes, "eligible_minutes": eligible,
                         "fraction": round(eligible / minutes, 4) if minutes else 0.0,
                         "target_minutes": target_minutes, "thermostat_minutes": thermostat_minutes},
            "signals": signals, "hits": hits, "false_positives": fps, "pending": pending,
            "lead_time_seconds": leads,
            "evaluation": {"signals": len(signals), "hits": len(hits),
                           "false_positives": len(fps), "pending": len(pending),
                           "detected_restarts": detected, "missed_restarts": missed,
                           "recall": detected / len(evaluable_restarts) if evaluable_restarts else None,
                           "hit_rate": round(len(hits) / (len(hits) + len(fps)), 4) if hits or fps else None}}
