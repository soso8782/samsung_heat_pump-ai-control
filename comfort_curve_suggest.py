"""Read-only, evidence-gated suggestions from historical heating and room data.

Suggestions summarize water targets that coincided with in-band room comfort in
comparable outdoor-temperature bins. The chronological holdout is descriptive
and does not establish that a suggested target will cause comfort.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sqlite3
from collections import defaultdict
from collections.abc import Mapping

DEFAULT_HISTORY_DAYS = 60
DEFAULT_BIN_WIDTH_C = 5.0
DEFAULT_MIN_TRAIN = 30
DEFAULT_MIN_HOLDOUT = 12
DEFAULT_MIN_PER_BIN = 4
DEFAULT_MIN_COVERAGE = 0.70
DEFAULT_COMFORT_BAND_C = 0.5


def _number(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def load_hourly(db_path, room_column="obyvacka", target_column="ciel", history_days=DEFAULT_HISTORY_DAYS):
    """Fetch hourly telemetry with a SQLite read-only connection."""
    for column in (room_column, target_column):
        if not column or not column.replace("_", "").isalnum():
            raise ValueError("invalid SQL column name")
    if history_days < 1:
        raise ValueError("history_days must be positive")
    uri = "file:%s?mode=ro" % os.path.abspath(db_path).replace("?", "%3f")
    con = sqlite3.connect(uri, uri=True, timeout=5)
    try:
        columns = {row[1] for row in con.execute("PRAGMA table_info(hourly)")}
        required = {"ts", "vonku", "wl", room_column, target_column}
        if not required.issubset(columns):
            return []
        optional = [name for name in ("tuv_min", "odmraz_min", "n", "kurenie_min", "beh_min") if name in columns]
        names = ["ts", "vonku", "wl", room_column, target_column] + optional
        newest = con.execute("SELECT MAX(ts) FROM hourly").fetchone()[0]
        if newest is None:
            return []
        sql = "SELECT %s FROM hourly WHERE ts>=? ORDER BY ts" % ",".join(names)
        return [dict(zip(names, row)) for row in con.execute(sql, (float(newest) - history_days * 86400,))]
    finally:
        con.close()


def suggest(rows, *, room_column="room_c", target_column="target_c", bin_width_c=DEFAULT_BIN_WIDTH_C,
            min_train=DEFAULT_MIN_TRAIN, min_holdout=DEFAULT_MIN_HOLDOUT,
            min_per_bin=DEFAULT_MIN_PER_BIN, min_coverage=DEFAULT_MIN_COVERAGE,
            comfort_band_c=DEFAULT_COMFORT_BAND_C):
    """Build supported temperature-band suggestions or withhold them.

    Rows are sorted by timestamp before a contiguous chronological split. Each
    emitted bin has enough training rows with room telemetry, enough in-band
    comfort rows to estimate an observed water target, and comparable holdout
    data in the same bin. DHW, defrost, low sample-count, and inactive hours are
    excluded. The suggestion is a descriptive historical association.
    """
    if (bin_width_c <= 0 or min_train < 1 or min_holdout < 1 or min_per_bin < 1
            or not 0 <= min_coverage <= 1 or comfort_band_c < 0):
        raise ValueError("invalid evidence gate")
    clean, excluded = [], {"invalid": 0, "dhw": 0, "defrost": 0, "low_coverage": 0}
    for row in rows:
        if not isinstance(row, Mapping):
            excluded["invalid"] += 1
            continue
        ts, outdoor, water = (_number(row.get(key)) for key in ("ts", "vonku", "wl"))
        room, target = _number(row.get(room_column)), _number(row.get(target_column))
        if ts is None or outdoor is None or water is None:
            excluded["invalid"] += 1
            continue
        if (_number(row.get("tuv_min")) or 0) > 0:
            excluded["dhw"] += 1
            continue
        if (_number(row.get("odmraz_min")) or 0) > 0:
            excluded["defrost"] += 1
            continue
        count = _number(row.get("n"))
        active = _number(row.get("kurenie_min", row.get("beh_min")))
        if (count is not None and count < 45) or (active is not None and active <= 0):
            excluded["low_coverage"] += 1
            continue
        clean.append({"ts": ts, "outdoor": outdoor, "water": water,
                      "room_error": room - target if room is not None and target is not None else None})
    clean.sort(key=lambda item: item["ts"])
    total = len(clean)
    result = {"status": "withheld_insufficient_evidence", "read_only": True,
              "causal_claim": False, "suggestions": [], "sample_count": total,
              "train_count": 0, "holdout_count": 0, "holdout_from": None, "holdout_to": None,
              "minimums": {"train": min_train, "holdout": min_holdout,
                           "per_bin": min_per_bin, "room_coverage": min_coverage},
              "excluded": excluded,
              "interpretation": "Historical association only. A suggested target has no measured causal comfort outcome."}
    if total < min_train + min_holdout:
        result["reason"] = "insufficient_history"
        return result
    target_split = total - max(min_holdout, int(round(total * 0.20)))
    boundaries = [index for index in range(min_train, total - min_holdout + 1)
                  if clean[index - 1]["ts"] < clean[index]["ts"]]
    if not boundaries:
        result["reason"] = "insufficient_timestamp_span"
        return result
    split = min(boundaries, key=lambda index: (abs(index - target_split), -index))
    train, holdout = clean[:split], clean[split:]
    result.update({"train_count": len(train), "holdout_count": len(holdout),
                   "holdout_from": holdout[0]["ts"], "holdout_to": holdout[-1]["ts"]})

    def bin_index(row):
        return math.floor(row["outdoor"] / bin_width_c)

    train_bins, holdout_bins = defaultdict(list), defaultdict(list)
    for row in train:
        train_bins[bin_index(row)].append(row)
    for row in holdout:
        holdout_bins[bin_index(row)].append(row)
    evidence = []
    for index in sorted(set(train_bins) & set(holdout_bins)):
        tr, ho = train_bins[index], holdout_bins[index]
        tr_room = [row for row in tr if row["room_error"] is not None]
        ho_room = [row for row in ho if row["room_error"] is not None]
        coverage = len(ho_room) / len(ho)
        comfortable = [row for row in tr_room if abs(row["room_error"]) <= comfort_band_c]
        if len(tr) < min_per_bin or len(ho) < min_per_bin or len(comfortable) < min_per_bin or coverage < min_coverage:
            continue
        # Median water target from training hours that coincided with comfort.
        vals = sorted(row["water"] for row in comfortable)
        middle = len(vals) // 2
        median = vals[middle] if len(vals) % 2 else (vals[middle - 1] + vals[middle]) / 2
        error = [abs(row["water"] - median) for row in ho]
        ho_comfort = sum(abs(row["room_error"]) <= comfort_band_c for row in ho_room)
        evidence.append({"outdoor_bin_c": [round(index * bin_width_c, 2), round((index + 1) * bin_width_c, 2)],
                         "suggested_water_target_c": round(median, 1), "train_count": len(tr),
                         "train_comfort_count": len(comfortable), "holdout_count": len(ho),
                         "holdout_room_coverage": round(coverage, 3),
                         "holdout_comfort_rate": round(ho_comfort / len(ho_room), 3),
                         "holdout_target_mae_c": round(sum(error) / len(error), 3)})
    # Overall coverage gate avoids presenting a sparse subset as broadly supported.
    room_count = sum(row["room_error"] is not None for row in holdout)
    overall_coverage = room_count / len(holdout) if holdout else 0
    result["holdout_room_coverage"] = round(overall_coverage, 3)
    result["supported_bin_count"] = len(evidence)
    if overall_coverage < min_coverage or not evidence:
        result["reason"] = "insufficient_comparable_coverage" if overall_coverage < min_coverage else "no_supported_comparable_bins"
        return result
    result["status"] = "descriptive_suggestions_available"
    result["suggestions"] = evidence
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--db", help="SQLite stats database, opened read-only")
    source.add_argument("--input", help="JSON array of hourly rows")
    parser.add_argument("--room-column", default="obyvacka")
    parser.add_argument("--target-column", default="ciel")
    parser.add_argument("--history-days", type=int, default=DEFAULT_HISTORY_DAYS)
    parser.add_argument("--bin-width-c", type=float, default=DEFAULT_BIN_WIDTH_C)
    parser.add_argument("--min-train", type=int, default=DEFAULT_MIN_TRAIN)
    parser.add_argument("--min-holdout", type=int, default=DEFAULT_MIN_HOLDOUT)
    parser.add_argument("--min-per-bin", type=int, default=DEFAULT_MIN_PER_BIN)
    parser.add_argument("--min-coverage", type=float, default=DEFAULT_MIN_COVERAGE)
    parser.add_argument("--comfort-band-c", type=float, default=DEFAULT_COMFORT_BAND_C)
    args = parser.parse_args(argv)
    if args.db:
        rows = load_hourly(args.db, args.room_column, args.target_column, args.history_days)
    else:
        with open(args.input, encoding="utf-8") as source_file:
            rows = json.load(source_file)
        if isinstance(rows, Mapping):
            rows = rows.get("rows")
        if not isinstance(rows, list):
            parser.error("input must be a JSON array or an object with a rows array")
    result = suggest(rows, room_column=args.room_column, target_column=args.target_column,
                     bin_width_c=args.bin_width_c, min_train=args.min_train,
                     min_holdout=args.min_holdout, min_per_bin=args.min_per_bin,
                     min_coverage=args.min_coverage, comfort_band_c=args.comfort_band_c)
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
