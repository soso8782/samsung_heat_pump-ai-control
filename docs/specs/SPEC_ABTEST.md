# Comparing room control with weather compensation alone

A selects curve offset control. B disables room regulation. Neither mode selects heating shutdown. Schedule 6, 8, 10 or 14 days from the next midnight. Repeat A B B A, starting in A. Discard midnight to 04:00 as a transition period.

## Behaviour and verification

GET /api/abtest reads the plan. POST /api/abtest_start accepts days. POST /api/abtest_stop requests a return to A. Store state under abtest in agent.db. Verify the ESP select after each change. Compare kWh divided by indoor–outdoor temperature difference and hours, alongside comfort, water temperature and starts. Incomplete or dissimilar days weaken confidence.

## Implementation

[`abtest.py`](../../abtest.py)

[Full historical specification in Slovak](../sk/specs/SPEC_ABTEST.md)
