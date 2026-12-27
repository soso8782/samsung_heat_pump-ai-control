# Upgrading from 2.11 to 2.14

[Slovak release notes](UPGRADE-2.11-2.14.sk.md) · [Changelog](../CHANGELOG.md)

These releases added reference-room selection, sensor comparison, a valve adjustment log and weekly summaries. Back up the profile, databases and local ESPHome wrapper. Upgrade the [bridge](../esphome/README.md) separately, then update the server from the installation directory with `./update.sh`.

Administrators can change the reference room under Rooms. A room change updates the profile and restarts services. Switching sensors for the same room does not require a restart. A/B tests block changes. The room chart records changes made in the UI and on the ESP. If the device and profile disagree, check the selected physical sensor before synchronizing.

The comparison displays spread, room target error, starts, electricity, COP and outdoor conditions. Interpret fewer than 48 hours or outdoor averages differing by more than 3 °C cautiously. The fallback sensor must belong to the same room.

| Configuration key | Default | Meaning |
| --- | --- | --- |
| CIDLO_STALE_MIN | 60 | Minutes before a missing-sensor warning. Zero disables it |
| SUHRN | 1 | Weekly report enabled |
| SUHRN_DEN | 1 | Monday, through 7 for Sunday |
| SUHRN_HODINA | 8 | Local delivery hour |

Administrator routes include POST `/api/riadiaca`, GET `/api/riadiaca/porovnanie?days=N`, GET `/api/suhrn?tyzden=YYYY-Www`, GET `/api/valves` and POST `/api/valve`.
