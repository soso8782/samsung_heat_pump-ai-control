# Agent and server architecture

The minute watchdog evaluates sensor health, alerts and scheduled operations independently of slower model calls. Agent decisions use the profile, recent measurements, prior lessons and intervention history. Routine checks can skip paid calls. A fallback model handles provider failures. Every proposed setting goes through a server-side allowlist, range, step and cooldown check.

## Behaviour and verification

The web UI uses authenticated UTF-8 JSON with X-Kurenie: 1 on writes. Keep notification subscriptions, intervention evaluations, DHW scheduling, room targets and weekly reports separate. Users can inspect a proposed action before enabling control. Record the original value and verify device readback before reporting success. Review the undo window and current value before restoring.

## Implementation

[`agent.py`](../../agent.py) · [`app.py`](../../app.py) · [`interventions.py`](../../interventions.py) · [`notify.py`](../../notify.py) · [`dhw.py`](../../dhw.py) · [`backup.sh`](../../backup.sh)

[Full historical specification in Slovak](../sk/specs/SPEC.md)
