"""Read-only export of explicitly mapped optional NASA zone sensors.

Optional NASA entities are supplied through ``NASA_OPTIONAL_ENTITIES`` and
interpreted by :mod:`nasa_capabilities`. This module never communicates with
the heat pump or issues bus commands.
"""
from __future__ import annotations

import math
import json
from typing import Any

import nasa_capabilities

_TEMPERATURE_MESSAGES = {"0x42d8", "0x42d9", "0x42d7", "0x42d4"}


def build_zone_telemetry(cfg: dict[str, Any] | None, now: int | None = None) -> list[dict[str, Any]]:
    """Return mapped optional sensor observations for the HA state endpoint.

    Results are ordered by the mapping's order in ``nasa_capabilities``. An
    absent mapping produces no entity. Stale or missing mapped entities remain
    represented with a null value and their status for diagnostics.
    """
    cfg = cfg if isinstance(cfg, dict) else {}
    mapping = cfg.get("NASA_OPTIONAL_ENTITIES", {})
    if isinstance(mapping, str):
        try:
            mapping = json.loads(mapping)
        except (ValueError, TypeError):
            return []
    if not isinstance(mapping, dict) or not any(isinstance(v, str) and v.strip() for v in mapping.values()):
        return []
    rows = nasa_capabilities.report(cfg, now=now)
    out: list[dict[str, Any]] = []
    for row in rows:
        if row.get("group") != "nasa_message" or not row.get("configured"):
            continue
        entity = row.get("entity")
        if not isinstance(entity, str) or not entity.strip():
            continue
        value = row.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            value = None
        out.append({
            "key": str(row.get("key") or ""),
            "message": str(row.get("label") or ""),
            "entity": entity,
            "status": row.get("status") if row.get("status") in ("fresh", "stale", "missing") else "missing",
            "age_s": row.get("age_s") if isinstance(row.get("age_s"), int) and row["age_s"] >= 0 else None,
            "value": value,
            "unit": "°C" if str(row.get("key") or "").lower().endswith(tuple(_TEMPERATURE_MESSAGES)) else None,
        })
    return out
