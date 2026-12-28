"""Read-only chronological validation helpers for cycle and comfort variants.

Callers supply already-computed historical predictions. This module does not
read databases, fit a live controller, or mutate the supplied records.
"""
import math
import argparse
import json
from collections.abc import Mapping


DEFAULT_HOLDOUT_FRACTION = 0.20
DEFAULT_MIN_TRAIN = 20
DEFAULT_MIN_HOLDOUT = 20
DEFAULT_MIN_IMPROVEMENT_C = 0.2


def _number(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _split(rows, holdout_fraction, min_train, min_holdout):
    """Return chronological train/holdout partitions, preserving timestamp groups."""
    if not 0 < holdout_fraction < 1:
        raise ValueError("holdout_fraction must be between 0 and 1")
    clean = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        ts = _number(row.get("ts"))
        if ts is not None:
            clean.append((ts, row))
    clean.sort(key=lambda pair: pair[0])
    n = len(clean)
    if n < min_train + min_holdout:
        return clean, [], "insufficient_history"
    target = max(min_train, int(n * (1 - holdout_fraction)))
    target = min(target, n - min_holdout)
    # Keep identical timestamps together so a timestamp cannot leak across split.
    boundaries = [i for i in range(min_train, n - min_holdout + 1)
                  if clean[i - 1][0] < clean[i][0]]
    if not boundaries:
        return clean, [], "insufficient_timestamp_span"
    target = min(boundaries, key=lambda i: (abs(i - target), -i))
    return clean[:target], clean[target:], "evaluated"


def _base_result(train, test, status):
    return {"status": status, "read_only": True, "train_count": len(train),
            "holdout_count": len(test), "holdout_from": test[0][0] if test else None,
            "holdout_to": test[-1][0] if test else None}


def validate_cycle_variants(rows, variant_names=None, *, holdout_fraction=DEFAULT_HOLDOUT_FRACTION,
                            min_train=DEFAULT_MIN_TRAIN, min_holdout=DEFAULT_MIN_HOLDOUT):
    """Compare boolean cycle-risk predictions against later observed outcomes.

    Each row has ``ts``, ``outcome`` and one boolean-like field per variant.
    Only complete, valid holdout cases are scored. A recommendation is withheld
    unless the holdout is large enough and at least one variant beats the
    first variant on F1. Variants remain caller-defined and are never fitted.
    """
    rows = list(rows)
    if variant_names is None:
        variant_names = sorted({str(k) for r in rows if isinstance(r, Mapping)
                                for k in r if k not in ("ts", "outcome")})
    names = list(variant_names)
    if not names or len(set(names)) != len(names):
        raise ValueError("variant_names must contain unique variant fields")
    train, test, status = _split(rows, holdout_fraction, min_train, min_holdout)
    result = _base_result(train, test, status)
    result.update({"variants": {}, "recommended_variant": None,
                   "recommendation_status": "withheld_insufficient_evidence"})
    if status != "evaluated":
        return result
    counts = {name: {"tp": 0, "fp": 0, "fn": 0, "tn": 0} for name in names}
    scored = 0
    for _, row in test:
        outcome = row.get("outcome")
        if outcome not in (True, False, 0, 1):
            continue
        outcome = bool(outcome)
        preds = {}
        for name in names:
            value = row.get(name)
            if value not in (True, False, 0, 1):
                break
            preds[name] = bool(value)
        if len(preds) != len(names):
            continue
        scored += 1
        for name, pred in preds.items():
            key = "tp" if pred and outcome else "fp" if pred else "fn" if outcome else "tn"
            counts[name][key] += 1
    result["scored_holdout_count"] = scored
    if scored < min_holdout:
        result["status"] = "insufficient_scored_holdout"
        return result
    for name, c in counts.items():
        precision = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else None
        recall = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else None
        f1 = 2 * precision * recall / (precision + recall) if precision is not None and recall is not None and precision + recall else 0.0
        result["variants"][name] = {**c, "precision": precision, "recall": recall, "f1": round(f1, 4)}
    baseline = result["variants"][names[0]]["f1"]
    best = max(names, key=lambda name: result["variants"][name]["f1"])
    if best != names[0] and result["variants"][best]["f1"] > baseline:
        result["recommended_variant"] = best
        result["recommendation_status"] = "candidate_improved_on_chronological_holdout"
    else:
        result["recommendation_status"] = "no_holdout_improvement"
    return result


def validate_curve_comfort(rows, *, holdout_fraction=DEFAULT_HOLDOUT_FRACTION,
                           min_train=DEFAULT_MIN_TRAIN, min_holdout=DEFAULT_MIN_HOLDOUT,
                           min_improvement_c=DEFAULT_MIN_IMPROVEMENT_C):
    """Evaluate supplied baseline/corrected comfort errors on future rows.

    Each row has ``ts``, ``baseline_error_c`` and ``corrected_error_c`` as
    absolute comfort-error values. A correction is only marked as a candidate
    when adequately sampled and its holdout MAE improves by the configured
    margin. The result is historical evidence, not a causal claim.
    """
    train, test, status = _split(rows, holdout_fraction, min_train, min_holdout)
    result = _base_result(train, test, status)
    result.update({"baseline_mae_c": None, "corrected_mae_c": None,
                   "improvement_c": None, "correction_status": "withheld_insufficient_evidence"})
    if status != "evaluated":
        return result
    pairs = []
    for _, row in test:
        baseline = _number(row.get("baseline_error_c"))
        corrected = _number(row.get("corrected_error_c"))
        if baseline is not None and corrected is not None and baseline >= 0 and corrected >= 0:
            pairs.append((baseline, corrected))
    result["scored_holdout_count"] = len(pairs)
    if len(pairs) < min_holdout:
        result["status"] = "insufficient_scored_holdout"
        return result
    base_mae = sum(p[0] for p in pairs) / len(pairs)
    corrected_mae = sum(p[1] for p in pairs) / len(pairs)
    improvement = base_mae - corrected_mae
    result.update({"baseline_mae_c": round(base_mae, 4),
                   "corrected_mae_c": round(corrected_mae, 4),
                   "improvement_c": round(improvement, 4)})
    if improvement >= min_improvement_c:
        result["correction_status"] = "candidate_improved_on_chronological_holdout"
    else:
        result["correction_status"] = "no_material_holdout_improvement"
    return result


def main(argv=None):
    """Run validation on a caller-exported JSON array without opening a DB."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("cycle", "comfort"), required=True)
    parser.add_argument("--input", required=True, help="JSON file containing historical prediction rows")
    parser.add_argument("--variants", help="comma-separated cycle prediction fields in comparison order")
    parser.add_argument("--holdout-fraction", type=float, default=DEFAULT_HOLDOUT_FRACTION)
    parser.add_argument("--min-train", type=int, default=DEFAULT_MIN_TRAIN)
    parser.add_argument("--min-holdout", type=int, default=DEFAULT_MIN_HOLDOUT)
    args = parser.parse_args(argv)
    with open(args.input, encoding="utf-8") as source:
        rows = json.load(source)
    if isinstance(rows, Mapping):
        rows = rows.get("rows")
    if not isinstance(rows, list):
        parser.error("input must be a JSON array, or an object with a rows array")
    common = {"holdout_fraction": args.holdout_fraction,
              "min_train": args.min_train, "min_holdout": args.min_holdout}
    if args.kind == "cycle":
        variants = [v.strip() for v in args.variants.split(",") if v.strip()] if args.variants else None
        result = validate_cycle_variants(rows, variants, **common)
    else:
        result = validate_curve_comfort(rows, **common)
    print(json.dumps(result, sort_keys=True, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
