# Window and door contacts

Read Home Assistant contact states using the server token. Keep entity IDs stable when changing labels, group membership and notification delays. Move sensors to the default group when deleting a group. Missing states are unknown.

## Behaviour and verification

GET /api/contacts lists groups. Use POST /api/contacts/sensor, /api/contacts/group and /api/contacts/group_delete to administer them. Status includes season and open windows. In winter, prolonged opening can explain heat loss. Avoid using ventilation periods as evidence for increasing the heating curve. Suppress winter-only warnings in summer.

## Implementation

[`contacts.py`](../../contacts.py)

[Full historical specification in Slovak](../sk/specs/SPEC_OKNA.md)
