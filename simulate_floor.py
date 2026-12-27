"""Offline synthetic heating traces for the read-only ``floor.report`` view.

This is a deliberately small first-order thermal model. It is useful for
exercising diagnostics and comparing qualitative response times. It is not a
building-energy model and should not be used to set real heating controls.
Run with no arguments to print the original 48-hour mixed-emitter report.
"""
import argparse
import json
import math
from unittest.mock import patch

import floor

START = 1_750_000_000
STEP_SECONDS = 15 * 60
HOURS = 48
EMITTERS = {
    # Approximate room response time constants in hours. These are illustrative
    # values, selected to preserve the expected fast/slow ordering.
    "radiator": {"tau": 2.0, "supply": 48.0, "return": 39.0},
    "floor": {"tau": 9.0, "supply": 34.0, "return": 29.0},
    "mixed": {"tau": 5.0, "supply": 40.0, "return": 33.0},
}


def _target(hour, scenario):
    if scenario == "morning_recovery":
        # A modest overnight setback with recovery scheduled for 06:00.
        local_hour = hour % 24
        return 19.0 if 22 <= local_hour or local_hour < 6 else 21.0
    if scenario == "manual_override":
        # Occupant raises the target for six hours beginning at hour 18.
        return 22.5 if 18 <= hour < 24 else 20.5
    return 21.0


def simulate(emitters="mixed", scenario="baseline"):
    """Return a report and model metadata for one synthetic 48-hour trace."""
    emitter = str(emitters).lower()
    scenario = str(scenario).lower()
    if emitter not in EMITTERS:
        raise ValueError("emitters must be radiator, floor, or mixed")
    if scenario not in {"baseline", "manual_override", "missing_sensor", "morning_recovery"}:
        raise ValueError("unsupported scenario")

    params = EMITTERS[emitter]
    profile = {
        "emitters": emitter,
        "house": {
            "sensors": {"supply": "supply", "return": "return", "flow": "flow"},
            "max_supply_c": 50 if emitter == "radiator" else 42,
            "min_flow_l_min": 9,
        },
        "zones": [{
            "key": "living", "name": "Living room", "minimum_c": 20.0,
            "sensors": {"temperature": "room", "floor": "slab", "humidity": "rh"},
        }],
    }
    samples = []
    room, slab = 19.3, 21.5
    count = HOURS * 3600 // STEP_SECONDS
    for i in range(count + 1):
        hour = i * STEP_SECONDS / 3600
        target = _target(hour, scenario)
        # Euler integration of a first-order zone model. A small outdoor-loss
        # term keeps temperature from tracking the target instantaneously.
        ambient = 8.0 + 2.0 * math.sin((hour - 8) * math.pi / 12)
        demand = max(-1.0, min(1.0, (target - room) / 2.0))
        equilibrium = ambient + (target - ambient) * (0.78 + 0.22 * max(demand, 0))
        room += (equilibrium - room) * (STEP_SECONDS / 3600) / params["tau"]
        slab += (room - slab) * (STEP_SECONDS / 3600) / 12.0
        ts = START + i * STEP_SECONDS
        samples.append((ts, round(room, 3)))

    # Sensor readings represent the end of the run. A missing sensor case is
    # explicit: omit the live room reading and age the final room sample beyond
    # floor.report's 15-minute fallback window.
    if scenario == "missing_sensor":
        samples = samples[:-2]
        room_state = None
    else:
        room_state = round(room, 1)
    states = {
        "supply": {"state": str(params["supply"])},
        "return": {"state": str(params["return"])},
        "flow": {"state": "12"},
        "slab": {"state": str(round(slab, 1))},
        "rh": {"state": "42"},
    }
    if room_state is not None:
        states["room"] = {"state": str(room_state)}

    with patch("common.tcq", return_value=samples):
        result = floor.report({"TC_DB": "simulation"}, None, START + HOURS * 3600, profile, states)
    result["simulation"] = {
        "scenario": scenario,
        "emitters": emitter,
        "step_minutes": STEP_SECONDS // 60,
        "model": "synthetic first-order zone response",
        "caveat": "Illustrative diagnostics test data, not a calibrated building or control prediction.",
        "room_temperature_c_at_hours": {
            str(h): (samples[round(h * 3600 / STEP_SECONDS)][1]
                     if round(h * 3600 / STEP_SECONDS) < len(samples) else None)
            for h in (0, 6, 18, 24, 30, 48)
        },
    }
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--emitters", choices=sorted(EMITTERS), default="mixed")
    parser.add_argument("--scenario", choices=("baseline", "manual_override", "missing_sensor", "morning_recovery"), default="baseline")
    args = parser.parse_args(argv)
    print(json.dumps(simulate(args.emitters, args.scenario), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
