#!/usr/bin/env python3
"""Read-only observational comparison of AI advise/control periods.

Uses hourly telemetry and the mode recorded in agent.runs. It never writes to
SQLite. Daily summaries are emitted only when each eligible hour has a recent
mode observation and all observed modes agree. Results are descriptive, not a
causal estimate of AI savings or comfort effects.
"""
import argparse
import bisect
import json
import math
import os
import sqlite3
import statistics
import time
from datetime import datetime, timedelta
from collections import defaultdict


def ro(path):
    uri = "file:%s?mode=ro" % os.path.abspath(path).replace("?", "%3f")
    return sqlite3.connect(uri, uri=True, timeout=5)


def columns(con, table):
    return {r[1] for r in con.execute("PRAGMA table_info(%s)" % table)}


def finite(v):
    try:
        v = float(v)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def load_modes(path, max_age):
    con = ro(path)
    try:
        have = columns(con, "runs")
        if not {"ts", "mode"}.issubset(have):
            raise RuntimeError("agent DB is missing runs.ts or runs.mode")
        rows = con.execute("SELECT ts, mode FROM runs WHERE mode IN ('off','advise','control') ORDER BY ts").fetchall()
        return [(int(ts), mode) for ts, mode in rows if finite(ts) is not None]
    finally:
        con.close()


def mode_at(ts, observations, max_age):
    lo, hi = 0, len(observations)
    while lo < hi:
        mid = (lo + hi) // 2
        if observations[mid][0] <= ts:
            lo = mid + 1
        else:
            hi = mid
    if lo == 0:
        return None
    observed_ts, mode = observations[lo - 1]
    return mode if ts - observed_ts <= max_age else None


def stable_hour_mode(start, observations, max_age):
    """Require the same recent mode at both ends and throughout the hour."""
    end = start + 3599
    mode = mode_at(start, observations, max_age)
    if mode is None or mode != mode_at(end, observations, max_age):
        return None
    lo = bisect.bisect_left(observations, (start, ""))
    hi = bisect.bisect_left(observations, (end + 1, ""))
    return mode if all(value == mode for _, value in observations[lo:hi]) else None


def load_hourly(path, room):
    con = ro(path)
    try:
        have = columns(con, "hourly")
        if not {"ts", "vonku"}.issubset(have):
            raise RuntimeError("stats DB hourly table must have ts and vonku")
        if room and room not in have:
            raise RuntimeError("room column %r is not in hourly table" % room)
        # Prefer calibrated compressor energy, falling back to estimated energy.
        energy = "kwh_cal" if "kwh_cal" in have else "kwh" if "kwh" in have else None
        fields = ["ts", "vonku", "n"]
        fields += [c for c in (room, "ciel", "tuv_min", "tuv", "tuv_ciel", "starty", "kurenie_min", "beh_min") if c and c in have and c not in fields]
        if energy:
            fields.append(energy)
        rows = con.execute("SELECT %s FROM hourly ORDER BY ts" % ",".join('"%s"' % c for c in fields)).fetchall()
        return fields, [dict(zip(fields, r)) for r in rows], energy
    finally:
        con.close()


def summarize_day(day, hours, room, energy, min_hours):
    # Days with enough telemetry and mode attribution are eligible.
    coverage = len(hours)
    if coverage < min_hours:
        return None
    modes = {h["mode"] for h in hours}
    if len(modes) != 1:
        return None
    mode = next(iter(modes))
    e = [finite(h.get(energy)) for h in hours] if energy else []
    e = [x for x in e if x is not None]
    outdoor = [finite(h.get("vonku")) for h in hours]
    outdoor = [x for x in outdoor if x is not None]
    comfort = []
    errors = []
    for h in hours:
        actual, target = finite(h.get(room)), finite(h.get("ciel"))
        if actual is not None and target is not None:
            errors.append(actual - target)
            comfort.append(actual < target - 0.5)
    room_values = [finite(h.get(room)) for h in hours]
    room_values = [x for x in room_values if x is not None]
    dhw = [finite(h.get("tuv_min")) for h in hours]
    return {"date": day, "mode": mode, "hours": coverage,
            "energy_kwh": sum(e) if len(e) == coverage else None,
            "energy_hours": len(e),
            "outdoor_c": statistics.mean(outdoor) if outdoor else None,
            "room_c_mean": statistics.mean(room_values) if room_values else None,
            "room_target_delta_c": statistics.mean(errors) if errors else None,
            "hours_below_target_minus_0_5c_pct": 100 * sum(comfort) / len(comfort) if comfort else None,
            "comfort_hours": len(comfort),
            "dhw_minutes": sum(dhw) if len(dhw) == coverage and all(x is not None for x in dhw) else None,
            "compressor_starts": sum(finite(h.get("starty")) or 0 for h in hours),
            "heating_minutes": sum(finite(h.get("kurenie_min", h.get("beh_min"))) or 0 for h in hours)}


def aggregate(days):
    out = {"days": len(days)}
    for key in ("energy_kwh", "outdoor_c", "room_c_mean", "room_target_delta_c", "hours_below_target_minus_0_5c_pct", "dhw_minutes", "compressor_starts", "heating_minutes"):
        vals = [d[key] for d in days if d.get(key) is not None]
        out[key + "_observed_days"] = len(vals)
        out[key + "_mean"] = round(statistics.mean(vals), 3) if vals else None
        out[key + "_median"] = round(statistics.median(vals), 3) if vals else None
    return out


# Fixed, predeclared calipers keep the matched sample interpretable and avoid
# tuning matching to the observed energy outcome. Values are daily means/totals.
MATCH_CALIPERS = {"outdoor_c": 2.0, "room_c_mean": 0.5,
                  "room_target_delta_c": 0.5, "dhw_minutes": 30.0}


def match_days(groups):
    """Greedy minimum-distance one-to-one matching on weather, comfort, DHW.

    Candidate pairs must be within every fixed caliper. Sorting all candidates
    by normalized Euclidean distance and then date makes ties deterministic.
    Energy and compressor starts are deliberately not matching variables.
    """
    advise, control = groups.get("advise", []), groups.get("control", [])
    candidates = []
    keys = tuple(MATCH_CALIPERS)
    for ai, a in enumerate(advise):
        for ci, c in enumerate(control):
            vals = [(finite(a.get(k)), finite(c.get(k))) for k in keys]
            if any(x is None or y is None for x, y in vals):
                continue
            # Only retain complete energy comparisons in the matched sample.
            if finite(a.get("energy_kwh")) is None or finite(c.get("energy_kwh")) is None:
                continue
            diffs = [abs(x-y) for x, y in vals]
            if any(d > MATCH_CALIPERS[k] for k, d in zip(keys, diffs)):
                continue
            distance = math.sqrt(sum((d / MATCH_CALIPERS[k]) ** 2 for k, d in zip(keys, diffs)))
            candidates.append((distance, a["date"], c["date"], ai, ci, diffs))
    candidates.sort()
    used_a, used_c, pairs = set(), set(), []
    for distance, adate, cdate, ai, ci, diffs in candidates:
        if ai in used_a or ci in used_c:
            continue
        used_a.add(ai); used_c.add(ci)
        a, c = advise[ai], control[ci]
        pairs.append({"advise_date": adate, "control_date": cdate,
                      "normalized_distance": round(distance, 3),
                      "absolute_covariate_differences": {k: round(d, 3) for k, d in zip(keys, diffs)},
                      "advise": a, "control": c,
                      "energy_kwh_difference_advise_minus_control": round(a["energy_kwh"] - c["energy_kwh"], 3)
                          if a.get("energy_kwh") is not None and c.get("energy_kwh") is not None else None})
    matched = {"advise": [p["advise"] for p in pairs], "control": [p["control"] for p in pairs]}
    return pairs, {m: aggregate(ds) for m, ds in matched.items()}


def paired_differences(pairs):
    """Describe the signed matched-day differences without extrapolating."""
    key = "energy_kwh_difference_advise_minus_control"
    values = [value for row in pairs if (value := finite(row.get(key))) is not None]
    return {
        "paired_days": len(values),
        "control_lower": sum(v > 0 for v in values),
        "advise_lower": sum(v < 0 for v in values),
        "equal": sum(v == 0 for v in values),
        "mean_advise_minus_control_kwh": round(statistics.mean(values), 3) if values else None,
        "range_advise_minus_control_kwh": [min(values), max(values)] if values else None,
    }


def expected_day_hours(day):
    """Number of local hourly starts in a calendar day, including DST days."""
    start = time.mktime(time.strptime(day, "%Y-%m-%d"))
    next_day = (datetime.strptime(day, "%Y-%m-%d") + timedelta(days=1)).strftime("%Y-%m-%d")
    end = time.mktime(time.strptime(next_day, "%Y-%m-%d"))
    return int(round((end - start) / 3600))


def complete_hourly_day(day, rows):
    expected = expected_day_hours(day)
    stamps = [finite(h.get("ts")) for h in rows]
    if len(rows) != expected or any(ts is None for ts in stamps):
        return False
    starts = sorted(int(ts) for ts in stamps)
    start = int(time.mktime(time.strptime(day, "%Y-%m-%d")))
    return starts == [start + 3600 * i for i in range(expected)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--stats-db", default=os.path.join(os.path.dirname(__file__), "stats.db"))
    ap.add_argument("--agent-db", default=os.path.join(os.path.dirname(__file__), "agent.db"))
    ap.add_argument("--room", required=True, help="reference-room column in stats.db hourly, for example detska")
    ap.add_argument("--mode-max-age-hours", type=float, default=2.0,
                    help="maximum age of a logged mode observation used to label an hour (default 2)")
    ap.add_argument("--min-day-hours", type=int, default=24)
    ap.add_argument("--from-date", type=lambda value: datetime.fromisoformat(value).date(),
                    help="first local calendar day to include")
    ap.add_argument("--to-date", type=lambda value: datetime.fromisoformat(value).date(),
                    help="last local calendar day to include")
    ap.add_argument("--strict-mode", action="store_true",
                    help="require consistent recent logged mode throughout each eligible hour")
    args = ap.parse_args()
    if args.from_date and args.to_date and args.from_date > args.to_date:
        ap.error("--from-date must be at or before --to-date")
    if args.mode_max_age_hours <= 0 or args.min_day_hours < 1:
        ap.error("mode max age and min-day-hours must be positive")
    fields, hourly, energy = load_hourly(args.stats_db, args.room)
    room = args.room
    if "ciel" not in fields:
        raise SystemExit("Hourly table has no ciel target, so room comfort cannot be evaluated")
    observations = load_modes(args.agent_db, args.mode_max_age_hours * 3600)
    by_day = defaultdict(list)
    hours_with_mode = 0
    for h in hourly:
        ts = finite(h.get("ts"))
        if ts is None:
            continue
        # stats hourly timestamps are hour starts. Attribute at the midpoint to
        # avoid assigning an hour based on a mode observation at its endpoint.
        day = datetime.fromtimestamp(ts).date()
        if (args.from_date and day < args.from_date) or (args.to_date and day > args.to_date):
            continue
        age = args.mode_max_age_hours * 3600
        mode = (stable_hour_mode(int(ts), observations, age) if args.strict_mode
                else mode_at(int(ts + 1800), observations, age))
        if mode is None or finite(h.get("n")) is None or h["n"] < 45:
            continue
        h["mode"] = mode
        by_day[day.isoformat()].append(h)
        hours_with_mode += 1
    daily_all = []
    mixed_or_short = 0
    incomplete = 0
    current_day = time.strftime("%Y-%m-%d", time.localtime())
    current_excluded = 0
    for day, rows in sorted(by_day.items()):
        if day == current_day:
            current_excluded += 1
            continue
        if len({r["mode"] for r in rows}) != 1:
            mixed_or_short += 1
            continue
        # A partial day can bias daily totals. Require every local hourly slot
        # to have usable, recent mode attribution, even if min-day-hours is lower.
        if len(rows) < args.min_day_hours or not complete_hourly_day(day, rows):
            incomplete += 1
            continue
        result = summarize_day(day, rows, room, energy, args.min_day_hours)
        if result:
            daily_all.append(result)
    groups = {m: [d for d in daily_all if d["mode"] == m] for m in ("advise", "control")}
    matched_pairs, matched_groups = match_days(groups)
    output = {
        "label": "observational, non-causal comparison",
        "source": {"stats_db": os.path.abspath(args.stats_db), "agent_db": os.path.abspath(args.agent_db),
                   "hourly_rows": len(hourly), "logged_mode_observations": len(observations),
                   "hours_with_recent_mode": hours_with_mode, "excluded_mixed_or_short_days": mixed_or_short,
                   "excluded_partial_or_incomplete_days": incomplete,
                   "excluded_current_day": current_excluded},
        "definitions": {"mode_assignment": ("consistent recent logged mode across each hour" if args.strict_mode else
                                            "latest logged agent.runs mode at or before each hourly midpoint, with configurable maximum age"),
                        "eligible_day": "at least min-day-hours attributed hourly rows, with one consistent mode all day",
                        "energy_column": energy, "comfort_room_column": room,
                        "comfort_metric": "mean room minus target and percent of observed room-hours below target by >0.5 C",
                        "dhw": "tuv_min is shown separately because hot-water heating affects energy and compressor starts",
                        "matching": {"method": "greedy one-to-one minimum normalized distance, deterministic date tie-break",
                                     "covariates": list(MATCH_CALIPERS), "calipers": MATCH_CALIPERS,
                                     "energy_requirement": "both days must have complete observed energy before pairing",
                                     "complete_day": "all local hourly starts must be present and have recent, consistent mode attribution",
                                     "coverage": "observed_days fields report non-missing daily values, including DHW coverage"}},
        "groups": {m: aggregate(ds) for m, ds in groups.items()},
        "daily": daily_all,
        "matched": {"pairs": matched_pairs, "groups": matched_groups,
                    "paired_differences": paired_differences(matched_pairs),
                    "warning": "Matched comparisons remain observational and may retain confounding."},
        "warning": "Mode exposure is inferred from run logs, which may be sparse. Weather, occupancy, tariffs, setpoints, and other interventions can confound differences. Do not interpret group differences as AI-caused savings or comfort changes."}
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
