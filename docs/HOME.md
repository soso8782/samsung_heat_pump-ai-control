# My home and heating zones

[Slovenčina](HOME.sk.md) · [Documentation](README.md)

Use **Settings → Device and home** as an administrator. Choose radiators, water-based underfloor heating or a mixed installation. Keep your existing room keys so historical measurements still match. If you have an existing profile, back it up before editing. The optional `house` section can be omitted entirely.

## Map your zones

1. Configure the heat pump and room temperature sources in the existing wizard. Select the reference room. Check the readings against physical sensors.
2. Open **My home and heating zones**. Enter the building area, heat loss and hydraulic layout if known. Leave unknown fields blank. Only enter the flow and supply limits specified for the circuit you actually measure.
3. Expand each room you want to map. Choose an emitter. Give every loop a unique identifier, such as `ground-01, ground-02`. A room can contain multiple loops. A mixed zone counts once in the total and once in each emitter group.
4. Choose Home Assistant entities from the suggestions or type their exact IDs. Use temperature sensors in °C, a flow sensor in L/min and humidity in %. Link a floor probe separately from the room probe. With a mixing valve, measure the manifold downstream of the valve. The heat-pump outlet may be at a different temperature.
5. Save, restart services through the wizard, then open **Analytics → Heating zones**. Verify the readings before enabling any existing control feature. Room trends use the collector's room history over the last 48 hours. A newly mapped sensor alone does not backfill history.

| Input | Purpose |
| --- | --- |
| Room probe, floor probe, humidity | Compare air and surface conditions in a zone |
| Supply, return and flow | Observe the circuit and compare readings with your design limits |
| Valve, thermostat, circulation pump, mixing valve, electricity meter | Display mapped HA states for context |
| Floor finish, screed depth, orientation and day/night targets | Record design and comfort information |

This panel is read-only. Mapping a switch does not issue commands. A trend over a selected interval includes sunlight, occupants and ventilation. It cannot establish how long a particular floor takes to heat up. Existing control features have their own settings. The automatic two-room radiator preset is restricted to radiator profiles.

## Try it offline

Run `python3 simulate_floor.py` from the repository root. It uses synthetic data. Review [example-house.json](../example-house.json) for the JSON structure. Replace every example ID with your own before use. The example contains firmware identifiers in Slovak because those names are part of the device interface.

## Troubleshooting

- **No suggestions** — check the server's HA URL, token and template access. Manual entry remains available.
- **Missing readings** — check entity spelling, units and availability. Confirm the application has been restarted after saving a profile.
- **No trend** — check room history in the daily view. The app needs at least two valid readings spanning 15 minutes.
- **Warning at zero flow** — check whether the pump was actually running. A snapshot during an idle period cannot diagnose a restriction.
- **Different local time** — the installer uses Europe/Bratislava. Review the systemd timezone and local scheduling before relying on automatic actions.

### Simulator profiles and scenarios

Use `--emitters radiator`, `--emitters floor` or `--emitters mixed`. The available scenarios are `baseline`, `manual_override`, `missing_sensor` and `morning_recovery`. For example, run `python3 simulate_floor.py --emitters floor --scenario morning_recovery` to see the response of the synthetic floor model after a scheduled setback. These traces help test the application. Their parameters are illustrative.
