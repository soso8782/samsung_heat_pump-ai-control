# Home Assistant integration

Configure the app address and a dedicated integration key in the Home Assistant config flow. The integration reads GET /api/ha/v1/state. Missing or invalid keys must return HTTP 401. Keep this key distinct from the Home Assistant long-lived token used in the other direction.

## Behaviour and verification

The /api/ha/v1 prefix also exposes mode, room_target, tuv_boost and run_now. Reuse normal application validation for actions. Optional MQTT discovery provides an alternative to the custom component. Keep control opt-in and use stable unique IDs when entity names change.

## Implementation

[`ha_api.py`](../../ha_api.py) · [`ha_ent.py`](../../ha_ent.py) · [`test_ha_api.py`](../../test_ha_api.py)

[Full historical specification in Slovak](../sk/specs/SPEC_ha_integracia.md)
