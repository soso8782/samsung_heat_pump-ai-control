"""Read-only offline review of a proposed heating curve against historical hours.

This review reports observational curve agreement and observed room comfort on a
chronological holdout. Historical telemetry cannot identify what comfort would
have been under a curve that was not operated, so no causal or change claim is
made and the result never writes to the controller or database.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
from collections.abc import Mapping

DEFAULT_HOLDOUT_FRACTION = 0.20
DEFAULT_MIN_TRAIN = 24
DEFAULT_MIN_HOLDOUT = 12
DEFAULT_MIN_ROOM_COVERAGE = 0.80


def _num(value):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _curve_points(curve):
    """Normalize [{outdoor_c, water_target_c}, ...] or pair arrays."""
    points = []
    for item in curve:
        if isinstance(item, Mapping):
            x = _num(item.get("outdoor_c"))
            y = _num(item.get("water_target_c"))
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            x, y = map(_num, item)
        else:
            raise ValueError("curve points must be objects or [outdoor, water] pairs")
        if x is None or y is None:
            raise ValueError("curve points must contain finite numbers")
        points.append((x, y))
    points.sort()
    if len(points) < 2 or len({x for x, _ in points}) != len(points):
        raise ValueError("curve must contain at least two unique outdoor temperatures")
    return points


def _predict(points, outdoor):
    if outdoor < points[0][0] or outdoor > points[-1][0]:
        return None
    for (x0, y0), (x1, y1) in zip(points, points[1:]):
        if x0 <= outdoor <= x1:
            return y0 + (y1 - y0) * (outdoor - x0) / (x1 - x0)
    return points[-1][1]


def load_hourly(db_path, room_column="obyvacka", target_column="ciel", history_days=60):
    """Read available relevant hourly columns using SQLite read-only mode."""
    for column in (room_column, target_column):
        if not column or not column.replace("_", "").isalnum():
            raise ValueError("invalid SQL column name")
    uri = "file:%s?mode=ro" % os.path.abspath(db_path).replace("?", "%3f")
    con = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        columns = {r[1] for r in con.execute("PRAGMA table_info(hourly)")}
        required = {"ts", "vonku", "wl", room_column, target_column}
        if not required.issubset(columns):
            return []
        optional = [c for c in ("tuv_min", "odmraz_min", "n", "kurenie_min", "beh_min") if c in columns]
        fields = ["ts", "vonku", "wl", room_column, target_column] + optional
        newest = con.execute("SELECT MAX(ts) FROM hourly").fetchone()[0]
        if newest is None:
            return []
        return [dict(zip(fields, row)) for row in con.execute(
            "SELECT %s FROM hourly WHERE ts>=? ORDER BY ts" % ",".join(fields),
            (float(newest) - history_days * 86400,))]
    finally:
        con.close()


def _split(rows, fraction, min_train, min_holdout):
    if not 0 < fraction < 1:
        raise ValueError("holdout_fraction must be between 0 and 1")
    clean = sorted(((ts, row) for row in rows if (ts := _num(row.get("ts"))) is not None), key=lambda x: x[0])
    n = len(clean)
    if n < min_train + min_holdout:
        return clean, [], "insufficient_history"
    target = min(max(min_train, int(n * (1 - fraction))), n - min_holdout)
    boundaries = [i for i in range(min_train, n - min_holdout + 1) if clean[i-1][0] < clean[i][0]]
    if not boundaries:
        return clean, [], "insufficient_timestamp_span"
    split = min(boundaries, key=lambda i: (abs(i-target), -i))
    return clean[:split], clean[split:], "evaluated"


def review(rows, curve, *, room_column="room_c", target_column="target_c",
           holdout_fraction=DEFAULT_HOLDOUT_FRACTION, min_train=DEFAULT_MIN_TRAIN,
           min_holdout=DEFAULT_MIN_HOLDOUT, min_room_coverage=DEFAULT_MIN_ROOM_COVERAGE):
    """Review curve-to-telemetry agreement and holdout comfort descriptively.

    Input rows need ``ts``, ``vonku``, ``wl`` and room/target columns. The proposed
    curve is interpolated only within its supplied outdoor-temperature range.
    Comfort is the absolute room-to-target deviation already observed in history.
    """
    points = _curve_points(curve)
    if min_train < 1 or min_holdout < 1 or not 0 <= min_room_coverage <= 1:
        raise ValueError("invalid evidence gate")
    clean = []
    excluded = {"invalid": 0, "dhw": 0, "defrost": 0, "low_coverage": 0, "outside_curve": 0}
    for row in rows:
        if not isinstance(row, Mapping):
            excluded["invalid"] += 1
            continue
        ts, outdoor, wl = (_num(row.get(k)) for k in ("ts", "vonku", "wl"))
        if ts is None or outdoor is None or wl is None:
            excluded["invalid"] += 1
            continue
        if (_num(row.get("tuv_min")) or 0) > 0:
            excluded["dhw"] += 1
            continue
        if (_num(row.get("odmraz_min")) or 0) > 0:
            excluded["defrost"] += 1
            continue
        n = _num(row.get("n"))
        if n is not None and n < 45:
            excluded["low_coverage"] += 1
            continue
        active = _num(row.get("kurenie_min", row.get("beh_min")))
        if active is not None and active <= 0:
            excluded["low_coverage"] += 1
            continue
        proposal = _predict(points, outdoor)
        if proposal is None:
            excluded["outside_curve"] += 1
            continue
        room, target = _num(row.get(room_column)), _num(row.get(target_column))
        clean.append({"ts": ts, "observed_wl": wl, "proposed_wl": proposal,
                      "room_error": abs(room-target) if room is not None and target is not None else None})
    train, test, status = _split(clean, holdout_fraction, min_train, min_holdout)
    result = {"status": status, "read_only": True, "causal_claim": False,
              "change_recommendation": None, "review_status": "withheld_insufficient_evidence",
              "sample_count": len(clean), "train_count": len(train), "holdout_count": len(test),
              "holdout_from": test[0][0] if test else None, "holdout_to": test[-1][0] if test else None,
              "excluded": excluded, "curve_support_outdoor_c": [points[0][0], points[-1][0]],
              "holdout": {"scored_count": 0, "curve_vs_observed_wl_mae_c": None,
                          "room_observation_count": 0, "room_coverage": 0.0,
                          "observed_room_error_mae_c": None},
              "interpretation": "Descriptive historical telemetry only. A curve not operated in these hours has no measured comfort outcome."}
    if status != "evaluated":
        return result
    residuals = [abs(r[1]["proposed_wl"] - r[1]["observed_wl"]) for r in test]
    comfort = [r[1]["room_error"] for r in test if r[1]["room_error"] is not None]
    coverage = len(comfort) / len(test) if test else 0
    result["holdout"].update({"scored_count": len(residuals),
        "curve_vs_observed_wl_mae_c": round(sum(residuals)/len(residuals), 3) if residuals else None,
        "room_observation_count": len(comfort), "room_coverage": round(coverage, 3),
        "observed_room_error_mae_c": round(sum(comfort)/len(comfort), 3) if comfort else None})
    result["review_status"] = "descriptive_holdout_available" if len(residuals) >= min_holdout and coverage >= min_room_coverage else "withheld_insufficient_room_evidence"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", help="SQLite stats database, opened read-only")
    parser.add_argument("--input", help="JSON array of hourly rows (alternative to --db)")
    parser.add_argument("--curve", required=True, help="JSON file with curve points")
    parser.add_argument("--room-column", default="obyvacka", help="room sensor column for --db, or JSON field")
    parser.add_argument("--target-column", default="ciel", help="desired room target column")
    parser.add_argument("--holdout-fraction", type=float, default=DEFAULT_HOLDOUT_FRACTION)
    parser.add_argument("--min-train", type=int, default=DEFAULT_MIN_TRAIN)
    parser.add_argument("--min-holdout", type=int, default=DEFAULT_MIN_HOLDOUT)
    parser.add_argument("--min-room-coverage", type=float, default=DEFAULT_MIN_ROOM_COVERAGE)
    args = parser.parse_args(argv)
    if bool(args.db) == bool(args.input):
        parser.error("provide exactly one of --db or --input")
    with open(args.curve, encoding="utf-8") as source:
        curve = json.load(source)
    if args.db:
        rows = load_hourly(args.db, args.room_column, args.target_column)
    else:
        with open(args.input, encoding="utf-8") as source:
            rows = json.load(source)
        if isinstance(rows, Mapping):
            rows = rows.get("rows")
        if not isinstance(rows, list):
            parser.error("input must be a JSON array, or an object with a rows array")
    result = review(rows, curve, room_column=args.room_column,
                    target_column=args.target_column,
                    holdout_fraction=args.holdout_fraction, min_train=args.min_train,
                    min_holdout=args.min_holdout, min_room_coverage=args.min_room_coverage)
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
