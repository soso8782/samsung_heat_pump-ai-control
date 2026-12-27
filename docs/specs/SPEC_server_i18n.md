# Server localisation

Translate error and status messages at the boundary using the request language. Use the configured household language for background tasks. Keep numbers numeric in JSON, translate only human-readable output and preserve stable machine identifiers.

## Behaviour and verification

The srv namespace shares the browser locale files. Maintain plural variants and identical interpolation fields. Test missing keys, fallback and English responses for Home Assistant failures, settings and administrative operations.

## Implementation

[`i18n.py`](../../i18n.py) · [`test_server_i18n.py`](../../test_server_i18n.py)

[Full historical specification in Slovak](../sk/specs/SPEC_server_i18n.md)
