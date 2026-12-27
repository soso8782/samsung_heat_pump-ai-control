# Heating curve against outdoor temperature

GET /api/akokuri reads a local date interval using od and do. Compare measured supply temperature and target water temperature with the weather-compensation curve. Show the offset separately from the base curve.

## Behaviour and verification

Use timestamped changes to identify settings in effect at the time. Exclude DHW, idle operation and defrost from steady space-heating comparisons. Expose sample coverage and avoid interpolating missing outdoor bins. Exercise empty, single-setting and changed-setting histories.

## Implementation

[`vonku.py`](../../vonku.py) · [`test_vonku.py`](../../test_vonku.py)

[Full historical specification in Slovak](../sk/specs/SPEC_akokuri.md)
