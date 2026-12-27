# Energy and coefficient of performance

Use measured electrical and heat energy when available. Otherwise, separate space heating and DHW, apply the configured flow source and calibrated electrical estimate, and retain provenance. Manufacturer capacity data is model-specific. Bound interpolation to the table and flag unavailable estimates.

## Behaviour and verification

Water heat output depends on flow rate and supply minus return temperature. Aggregate COP as total delivered heat divided by total electrical input over matching intervals. Avoid averaging instantaneous ratios. Exclude invalid denominators. Check meter resets, missing model tables and incomplete intervals before comparing days.

## Implementation

[`stats.py`](../../stats.py) · [`energia.py`](../../energia.py) · [`test_cop.py`](../../test_cop.py)

[Full historical specification in Slovak](../sk/specs/SPEC_cop.md)
