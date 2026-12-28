"""Read-only timestamp audit of morning radiator restoration evidence.

This reports local ``rad_history`` observations and the controller's bounded
persisted restore readback records. It cannot establish which component caused
a history observation or whether a radiator physically heated the room.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sqlite3
from pathlib import Path
from zoneinfo import ZoneInfo

DEFAULT_ROOMS = ("spalna", "detska")
ENTITY_ROOMS = {
    "climate.spalna_radiator": "spalna",
    "climate.detska_radiator": "detska",
}
TOLERANCE = 0.11


def _read_state(connection):
    row = connection.execute("SELECT v FROM state WHERE k=?", ("noc_radiatory",)).fetchone()
    if not row:
        return {}
    try:
        result = json.loads(row[0])
    except (TypeError, ValueError):
        return {}
    return result if isinstance(result, dict) else {}


def _stamp(day: dt.date, clock: str, zone: ZoneInfo) -> float:
    hour, minute = (int(part) for part in clock.split(":"))
    return dt.datetime.combine(day, dt.time(hour, minute), zone).timestamp()


def audit(db_path, day, restore_at="07:00", grace_minutes=60, zone_name="Europe/Bratislava",
          rooms=DEFAULT_ROOMS, expected_targets=None):
    """Return per-room evidence labels: observed, late, missing, or manual.

    ``observed`` means a goal matching the persisted original was recorded in
    the expected window. ``late`` means the first matching record came later.
    ``manual`` requires the controller snapshot to explicitly mark manual.
    ``missing`` means available evidence has no matching record. No label
    asserts that the controller caused a history observation.
    """
    day = dt.date.fromisoformat(day) if isinstance(day, str) else day
    zone = ZoneInfo(zone_name)
    start = _stamp(day, restore_at, zone)
    deadline = start + max(0, int(grace_minutes)) * 60
    end = _stamp(day + dt.timedelta(days=1), restore_at, zone)
    uri = Path(db_path).resolve().as_uri() + "?mode=ro"
    with sqlite3.connect(uri, uri=True) as con:
        state = _read_state(con)
        has_history = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='rad_history'").fetchone()
        rows = []
        if has_history:
            rows = con.execute(
                "SELECT ts,room,goal FROM rad_history WHERE ts>=? AND ts<? ORDER BY ts",
                (start, end),
            ).fetchall()
    by_room = {room: [] for room in rooms}
    for ts, raw_room, goal in rows:
        room = ENTITY_ROOMS.get(raw_room, raw_room)
        if room in by_room:
            by_room[room].append((float(ts), goal))
    stored_rooms = state.get("rooms") if isinstance(state.get("rooms"), dict) else {}
    audit_events = state.get("restore_audit") if isinstance(state.get("restore_audit"), list) else []
    results = []
    for room in rooms:
        entry = stored_rooms.get(room) if isinstance(stored_rooms.get(room), dict) else {}
        manual = bool(entry.get("manual"))
        explicit = room in (expected_targets or {})
        room_events = [event for event in audit_events if isinstance(event, dict)
                       and event.get("date") == day.isoformat() and event.get("room") == room]
        expected = expected_targets[room] if explicit else entry.get("original")
        try:
            expected = float(expected) if expected is not None else None
        except (TypeError, ValueError):
            expected = None
        if expected is None and not explicit and room_events:
            try:
                expected = float(room_events[-1].get("target"))
            except (TypeError, ValueError):
                expected = None
        matches = [(ts, float(goal)) for ts, goal in by_room[room]
                   if expected is not None and goal is not None and abs(float(goal) - expected) <= TOLERANCE]
        if manual:
            status, matched = "manual", None
        elif matches:
            ts, observed_goal = matches[0]
            status = "observed" if ts <= deadline else "late"
            matched = {"ts": ts, "goal": observed_goal}
        else:
            status, matched = "missing", None
        controller_events = []
        for event in room_events:
            try:
                event_target = float(event.get("target"))
            except (TypeError, ValueError):
                continue
            if expected is not None and abs(event_target - expected) <= TOLERANCE:
                controller_events.append({
                    "ts": event.get("ts"),
                    "target": event_target,
                    "confirmation": "readback_observed",
                    "write_acknowledged": bool(event.get("write_acknowledged")),
                })
        controller_restore = controller_events[-1] if controller_events else None
        results.append({
            "room": room,
            "status": status,
            "expected_goal": expected,
            "expected_source": "provided" if explicit else "app_state" if entry.get("original") is not None else "controller_audit" if expected is not None else None,
            "matching_observation": matched,
            "app_last_tick": state.get("last_tick"),
            "app_active": state.get("active"),
            "manual_flag": manual,
            "history_rows_in_window": len(by_room[room]),
            "controller_restore": controller_restore,
        })
    return {
        "date": day.isoformat(),
        "restore_at": restore_at,
        "deadline_ts": deadline,
        "timezone": zone_name,
        "read_only": True,
        "causal_inference": False,
        "rooms": results,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("db", help="agent SQLite database")
    parser.add_argument("date", help="local restoration date, YYYY-MM-DD")
    parser.add_argument("--restore-at", default="07:00", help="local expected restoration time")
    parser.add_argument("--grace-minutes", type=int, default=60)
    parser.add_argument("--timezone", default="Europe/Bratislava")
    parser.add_argument("--expected", action="append", default=[], metavar="ROOM=°C",
                        help="independently verified pre-night target for the selected date")
    args = parser.parse_args(argv)
    targets = {}
    for value in args.expected:
        room, sep, goal = value.partition("=")
        try:
            number = float(goal)
            if not sep or room not in DEFAULT_ROOMS or not 5 <= number <= 35:
                raise ValueError()
        except ValueError:
            parser.error("--expected requires spalna=°C or detska=°C between 5 and 35")
        targets[room] = number
    print(json.dumps(audit(args.db, args.date, args.restore_at, args.grace_minutes, args.timezone, expected_targets=targets),
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
