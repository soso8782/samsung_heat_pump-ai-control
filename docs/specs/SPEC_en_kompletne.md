# English agent and integration output

UI_LANG selects the household language for generated prompts, notifications and newly recorded events. Browser language controls the interactive interface. Existing stored summaries retain their language. Keep firmware labels and API values stable.

## Behaviour and verification

Compare English and Slovak prompt structure, numerical limits and JSON contracts on the same fixtures. Keep English model instructions independent of the Slovak prompt. A deliberate Slovak prompt change requires a reviewed snapshot update.

## Implementation

[`agent.py`](../../agent.py) · [`test_en_kompletne.py`](../../test_en_kompletne.py) · [`test_en_snapshot_sk.json`](../../test_en_snapshot_sk.json)

[Full historical specification in Slovak](../sk/specs/SPEC_en_kompletne.md)
