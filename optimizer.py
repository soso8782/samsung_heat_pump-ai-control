"""Offline, advisory 24-hour heat-pump scheduling simulation.

This module never connects to or sends commands to a heat pump.
"""

from __future__ import annotations

import math
from statistics import median


def _number(row, key, default):
    try:
        value = float(row.get(key, default))
        return value if math.isfinite(value) else default
    except (AttributeError, TypeError, ValueError):
        return default


def _solve(a, b):
    """Small Gaussian elimination solver; returns None if singular."""
    n = len(b)
    m = [list(map(float, a[i])) + [float(b[i])] for i in range(n)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(m[r][col]))
        if abs(m[pivot][col]) < 1e-10:
            return None
        m[col], m[pivot] = m[pivot], m[col]
        scale = m[col][col]
        m[col] = [v / scale for v in m[col]]
        for r in range(n):
            if r == col:
                continue
            scale = m[r][col]
            m[r] = [x - scale * y for x, y in zip(m[r], m[col])]
    return [m[i][-1] for i in range(n)]


def _features(prev, current):
    return [1.0, prev["room"], current["outdoor"], current["kw"] * current["cop"]]


def _fit(rows):
    gram = [[0.0] * 4 for _ in range(4)]
    rhs = [0.0] * 4
    for x, y in rows:
        for i in range(4):
            rhs[i] += x[i] * y
            for j in range(4):
                gram[i][j] += x[i] * x[j]
    # Tiny ridge on predictors keeps short/flat histories usable.
    for i in range(1, 4):
        gram[i][i] += 1e-5
    coeff = _solve(gram, rhs)
    if coeff and 0 < coeff[1] < 1 and 0 < coeff[2] < 1 and coeff[3] > 0:
        return coeff
    # Thermostat feedback can invert a least-squares heating coefficient.
    # Estimate heat loss during steady heating and inertia during warm-up.
    losses, capacities = [], []
    for (_, room, outdoor, heat), end in rows:
        rise = end - room
        if room - outdoor >= 5 and 0.1 <= heat <= 40:
            if abs(rise) <= 0.15:
                losses.append(heat / (room - outdoor))
            elif 0.2 <= rise <= 2:
                capacities.append(heat / rise)
    if len(losses) >= 24 and len(capacities) >= 8:
        gain = 1 / median(capacities)
        loss = median(losses) * gain
        if 0 < loss < 1:
            return [0.0, 1-loss, loss, gain]
    # No identifiable heat response. Use persistence for display only.
    return [0.0, 1.0, 0.0, 0.0]


def _predict(coeff, room, outdoor, electric_kw, cop):
    return coeff[0] + coeff[1] * room + coeff[2] * outdoor + coeff[3] * electric_kw * cop


def _cop_for(outdoor, history):
    """Use observed COP by outdoor-temperature band, with a physical fallback."""
    samples = [max(1.0, _number(r, "cop", 0.0)) for r in history
               if isinstance(r, dict) and r.get("cop") is not None
               and abs(_number(r, "outdoor", outdoor) - outdoor) < 3.0]
    if samples:
        return sum(samples) / len(samples)
    return max(1.4, min(4.5, 2.6 + 0.12 * outdoor))


def _training_pairs(history):
    normalized = []
    room = 20.0
    outdoor = 5.0
    for item in history:
        item = item if isinstance(item, dict) else {}
        room = _number(item, "room", room)
        outdoor = _number(item, "outdoor", outdoor)
        raw_kw = item.get("kw") if isinstance(item, dict) else None
        try:
            kw = float(raw_kw) if raw_kw is not None else None
            if kw is not None and not math.isfinite(kw):
                kw = None
        except (TypeError, ValueError):
            kw = None
        raw_ts = item.get("ts") if isinstance(item, dict) else None
        try:
            ts = float(raw_ts) if raw_ts is not None else None
            if ts is not None and not math.isfinite(ts):
                ts = None
        except (TypeError, ValueError):
            ts = None
        normalized.append({"room": room, "outdoor": outdoor,
                           "kw": max(0.0, kw) if kw is not None else None,
                           "cop": max(1.0, _number(item, "cop", _cop_for(outdoor, ()))), "ts": ts})
    pairs = []
    for i in range(1, len(normalized)):
        prev, cur = normalized[i - 1], normalized[i]
        # Training assumes hourly samples. Skip rows without measured electric
        # input, and skip timestamped transitions that are not approximately 1h.
        if cur["kw"] is None:
            continue
        if prev["ts"] is not None and cur["ts"] is not None:
            delta = cur["ts"] - prev["ts"]
            if not 2700 <= delta <= 4500:
                continue
        pairs.append((i, _features(prev, cur), cur["room"]))
    return normalized, pairs


def simulate(history, forecast, target=22.0):
    """Return a JSON-serializable 24h plan and holdout one-step room MAE.

    `forecast` is hourly dictionaries with outdoor, cop and price fields.
    Missing values are filled from recent history or conservative defaults.
    """
    history = list(history or [])
    forecast = list(forecast or [])[:24]
    target = float(target)
    normalized, pairs = _training_pairs(history)
    start_room = normalized[-1]["room"] if normalized else target

    # Chronological holdout: fit on the first 80% of transitions and score the
    # remaining transitions. For very short histories report unavailable as 0.
    holdout_start = max(1, int(len(pairs) * 0.8))
    mae = 0.0
    validation = []
    if len(pairs) - holdout_start >= 1:
        hold_coeff = _fit([(x, y) for _, x, y in pairs[:holdout_start]])
        for i, _, _ in pairs[holdout_start:]:
            pred = _predict(hold_coeff, normalized[i - 1]["room"], normalized[i]["outdoor"],
                            normalized[i]["kw"], normalized[i]["cop"])
            validation.append({"actual": round(normalized[i]["room"], 3),
                               "predicted": round(pred, 3)})
        errors = [abs(v["actual"] - v["predicted"]) for v in validation]
        if errors:
            mae = sum(errors) / len(errors)
    coeff = _fit([(x, y) for _, x, y in pairs]) if pairs else [0.0, 0.96, 0.04, 0.02]

    last_outdoor = normalized[-1]["outdoor"] if normalized else 5.0
    weather = []
    for i in range(24):
        f = forecast[i] if i < len(forecast) and isinstance(forecast[i], dict) else {}
        weather.append({"outdoor": _number(f, "outdoor", last_outdoor),
                        "cop": max(1.0, _number(f, "cop", _cop_for(_number(f, "outdoor", last_outdoor), history))),
                        "price": max(0.0, _number(f, "price", 0.25))})

    # Dynamic programming over a 0.25 C state grid and four electric power
    # choices. Cost combines grid electricity cost, comfort, and switching.
    step = 0.25
    low, high = target - 3.0, target + 3.0
    states = [low + i * step for i in range(round((high - low) / step) + 1)]
    observed = sorted(r["kw"] for r in normalized if r["kw"] and r["kw"] >= 0.1)
    peak = observed[int(0.95 * (len(observed)-1))] if observed else 1.8
    actions = (0.0, peak / 3, 2 * peak / 3, peak)
    # Maintain a short horizon state with prior action to price cycling.
    state_id = lambda t: round((t - low) / step)
    value = {(state_id(t), a): 0.0 for t in states for a in actions}
    policy = []
    for hour in reversed(range(24)):
        w = weather[hour]
        next_value = {}
        choices = {}
        for room in states:
            keyroom = state_id(room)
            for previous_action in actions:
                best_cost, best_action = float("inf"), 0.0
                for action in actions:
                    next_room = _predict(coeff, room, w["outdoor"], action, w["cop"])
                    bounded = min(high, max(low, next_room))
                    energy_cost = action * w["price"]
                    comfort = 1.8 * (next_room - target) ** 2
                    cycling = 0.035 if (action > 0) != (previous_action > 0) else 0.0
                    # Interpolate for slow buildings whose hourly change is below one grid step.
                    position = (bounded - low) / step
                    left = min(len(states) - 2, int(position))
                    fraction = position - left
                    future = ((1 - fraction) * value[(left, action)]
                              + fraction * value[(left + 1, action)])
                    score = energy_cost + comfort + cycling + future
                    if score < best_cost:
                        best_cost, best_action = score, action
                next_value[(keyroom, previous_action)] = best_cost
                choices[(keyroom, previous_action)] = best_action
        value = next_value
        policy.append(choices)
    policy.reverse()

    planned, baseline = [], []
    room = start_room
    prev_action_raw = max(0.0, _number(history[-1], "kw", 0.0)) if history else 0.0
    prev_action = min(actions, key=lambda a: abs(a - prev_action_raw))
    baseline_room, baseline_prev = room, prev_action
    total_cost = baseline_cost = 0.0
    for hour, w in enumerate(weather):
        state_key = state_id(min(high, max(low, room)))
        action = policy[hour].get((state_key, prev_action), 0.0)
        next_room = _predict(coeff, room, w["outdoor"], action, w["cop"])
        bill = action * w["price"]
        total_cost += bill
        planned.append({"room": round(next_room, 3), "kw": round(action, 3), "cost": round(bill, 4)})
        prev_action, room = action, next_room

        # Reference baseline: a target +/-0.25 C thermostat with same plant model.
        baseline_action = actions[2] if baseline_room < target - 0.25 else 0.0 if baseline_room > target + 0.25 else baseline_prev
        baseline_next = _predict(coeff, baseline_room, w["outdoor"], baseline_action, w["cop"])
        baseline_cost += baseline_action * w["price"]
        baseline_room, baseline_prev = baseline_next, baseline_action

    return {"hours": planned, "mae": round(mae, 4), "validation": validation,
            "cost": round(total_cost, 4), "baseline_cost": round(baseline_cost, 4), "status": "ok"}
