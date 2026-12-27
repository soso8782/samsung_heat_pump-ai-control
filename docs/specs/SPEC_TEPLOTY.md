# Additional temperature sensors

Use the same Home Assistant connection and groups as window contacts. Record enabled readings with timestamps and keep aliases, kind, low and high alarm thresholds separate from the raw entity ID. Missing readings must never become zero.

## Behaviour and verification

GET /api/temps returns health, sensor kinds and groups. POST /api/temps/sensor changes metadata and alert thresholds. POST /api/temps/settings sets the notification delay. The daily view aggregates min, mean and max per sensor. Supplemental sensors provide context for learning. Select room-control sources explicitly in the installation profile.

## Implementation

[`temps.py`](../../temps.py) · [`contacts.py`](../../contacts.py)

[Full historical specification in Slovak](../sk/specs/SPEC_TEPLOTY.md)
