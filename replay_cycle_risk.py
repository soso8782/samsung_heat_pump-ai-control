"""Read-only comparison of fixed cycle warnings on completed local days."""
import argparse
from collections import Counter
import datetime
import json

import casova_os
import common
import cycle_risk


VARIANTS = {
    "baseline": {},
    "closer_to_target": {"margin": 0.5},
    "demand_off_only": {"require_demand_off": True},
    # Uses a five-minute past-only decrease in water offset as an additional
    # filter. It is an offline candidate and does not update live settings.
    "approaching_target": {"require_approaching": True},
    # Requires an observed heat-demand on→off transition in the previous
    # 15 minutes plus the same five-minute past-only water approach feature.
    "demand_transition_water": {"require_recent_demand_off": True,
                                 "demand_transition_window_s": 900,
                                 "require_approaching": True},
}


def replay(cfg, days, today=None):
    today = today or datetime.date.today()
    split = max(1, days // 4)
    result = {"earlier_days": {}, "holdout_days": {}, "holdout_day_count": split,
              "day_order": "oldest_to_newest"}
    for name, options in VARIANTS.items():
        earlier, holdout = Counter(), Counter()
        for ago in range(days, 0, -1):
            day = today - datetime.timedelta(days=ago)
            a, b = casova_os._bounds(day.isoformat())
            report = cycle_risk.report(cfg, a, b, **options)
            counts = holdout if ago <= split else earlier
            for key in ("hits", "false_positives", "pending", "detected_restarts", "missed_restarts"):
                counts[key] += report["evaluation"][key]
        for window, counts in (("earlier_days", earlier), ("holdout_days", holdout)):
            alerts = counts["hits"] + counts["false_positives"]
            restarts = counts["detected_restarts"] + counts["missed_restarts"]
            result[window][name] = {
                **counts,
                "precision": counts["hits"] / alerts if alerts else None,
                "recall": counts["detected_restarts"] / restarts if restarts else None,
            }
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=28, choices=range(8, 61), metavar="8–60")
    print(json.dumps(replay(common.load_cfg(), parser.parse_args().days), indent=2))
