# Room temperatures by outdoor conditions

GET /api/vonku accepts od, do and krok for the date range and outdoor temperature bin width. Group valid room samples by outdoor temperature and show minimum, maximum, average and observation count.

## Behaviour and verification

Distinguish empty bins from measured zero. Use profile room names, report incomplete coverage and keep date validation on the server. Test small ranges, missing rooms, invalid steps, and the 30-day performance case.

## Implementation

[`vonku.py`](../../vonku.py) · [`test_vonku.py`](../../test_vonku.py)

[Full historical specification in Slovak](../sk/specs/SPEC_vonku.md)
