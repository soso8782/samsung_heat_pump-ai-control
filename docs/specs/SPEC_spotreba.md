# Electricity use and estimated cost

GET /api/spotreba?od=&do= returns daily household and heat-pump consumption for a selected period. Without an explicit range use the billing period. Keep household meter totals distinct from estimated heat-pump input.

## Behaviour and verification

Use the local tariff and billing dates when estimating cost. Missing meter periods are gaps. Avoid double-counting the heat pump in the household total. Test the read-only user path, invalid dates, daylight-saving transitions and annual ranges.

## Implementation

[`spotreba.py`](../../spotreba.py) · [`ha_cost.py`](../../ha_cost.py)

[Full historical specification in Slovak](../sk/specs/SPEC_spotreba.md)
