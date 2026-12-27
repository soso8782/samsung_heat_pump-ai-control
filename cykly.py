"""Daily compressor-start breakdown from Samsung minute samples."""

from collections import defaultdict

import stats


_KEYS = ("total", "defrost", "dhw", "normal", "short", "repeated", "unknown", "run", "coverage")


def breakdown(cfg, a, b):
    """Summarize compressor runs over [a, b) using minute frequency samples.

    ``short`` is a restart following a 1–5 minute compressor pause. Repeated
    pauses are moved into the separate ``repeated`` bucket when at least two
    such starts occur in an hour. Defrost and DHW starts take precedence.
    """
    a, b = int(a), int(b)
    out = {k: 0 for k in _KEYS}
    out["events"] = []
    if b <= a:
        return out
    ent = stats.TC.get("freq", "")
    if not ent:
        return out

    tc = stats._tc(cfg)
    try:
        # Six prior samples cover the entire short-pause window at midnight.
        rows = tc.execute(
            "SELECT ts, value FROM samples WHERE entity=? AND ts>=? AND ts<? "
            "AND value IS NOT NULL ORDER BY ts", (ent, a - 360, b))
        valve, defrost = stats._tracks(tc, a - 360, b)
        prior = last_on = None
        zeros = 0
        for ts, val in rows:
            if prior is None or ts - prior != 60:
                zeros = 0
                last_on = None
            prior = ts
            if ts >= a:
                out["coverage"] += 1
                out["run"] += int(val > 0)
            if val <= 0:
                zeros += 1
                continue
            if ts >= a and zeros:
                if any(defrost.at(ts - i * 60) is True for i in range(7)):
                    kind = "defrost"
                elif any(valve.at(ts - i * 60) == "tank" for i in range(7)):
                    kind = "dhw"
                elif zeros > 5:
                    kind = "normal"
                elif last_on is None:
                    kind = "unknown"
                else:
                    kind = "short"
                out["total"] += 1
                out[kind] += 1
                out["events"].append({"ts": ts, "kind": kind,
                                      "pause": zeros * 60 if last_on is not None else None})
            last_on = ts
            zeros = 0
    finally:
        tc.close()

    by_hour = defaultdict(list)
    for ev in out["events"]:
        if ev["kind"] == "short":
            by_hour[ev["ts"] // 3600].append(ev)
    for group in by_hour.values():
        if len(group) >= 2:
            for ev in group:
                ev["kind"] = "repeated"
                out["short"] -= 1
                out["repeated"] += 1
    return out
