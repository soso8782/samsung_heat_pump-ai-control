# Portable installation profiles

The profile binds hardware, room keys, reference room, entity names, Home Assistant sources, manufacturer model and control limits. Validate the complete profile before saving. Reload services after changing the room set or sensor mapping.

## Behaviour and verification

GET /api/profil returns the administrator wizard data. POST /api/profil validates and saves the profil object. GET /api/status exposes a reduced profil_info summary. Statistics need stable room keys across migrations. Missing optional sensors and model tables must not prevent monitoring.

## Implementation

[`profil.py`](../../profil.py) · [`test_v2_jadro.py`](../../test_v2_jadro.py) · [`test_v2_web.py`](../../test_v2_web.py) · [`test_v2_stats.py`](../../test_v2_stats.py)

[Full historical specification in Slovak](../sk/specs/SPEC_v2.md)
