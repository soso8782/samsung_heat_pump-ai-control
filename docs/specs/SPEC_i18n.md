# Web localisation

Load matching keys from locales/en.json and locales/sk.json. Keep metadata first, sort the remaining keys and preserve placeholder names across languages. Use data-i18n for labels and t() for generated text. Escape dynamic content and keep HTML in reviewed HTML keys.

## Behaviour and verification

Exercise both locales with missing data, plurals, decimal formatting, dates and long labels. Preserve stable API fields and internal identifiers. Run syntax checks on inline scripts and the browser suite in both roles.

## Implementation

[`ui.html`](../../ui.html) · [`stats_ui.js`](../../stats_ui.js) · [`test_i18n.py`](../../test_i18n.py)

[Full historical specification in Slovak](../sk/specs/SPEC_i18n.md)
