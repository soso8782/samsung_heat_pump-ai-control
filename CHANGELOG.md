# Changelog

Format follows [Keep a Changelog](https://keepachangelog.com/1.1.0/), with versions following [Semantic Versioning](https://semver.org/).

## [4.9.0] – 2027-01-02

- Optional per-room window setbacks for radiator valves. Choose the delay after opening and closing in both heating panels.

## [4.8.2] – 2027-01-02

- Share ignored window readings between the heating app and the Home Assistant sidebar (integration 2.16.0).

## [4.8.1] – 2027-01-02

- Admins can ignore a stuck window reading from Overview or Sensors → Windows and doors. Heating, ventilation statistics and reminders resume when the sensor reports closed or monitoring is restored manually.

## [4.8.0] – 2027-01-02

- Use Zigbee2MQTT directly for temperatures and supported radiator valves. M5Stack firmware 3.2.0 accepts reference-room updates even while Home Assistant is unavailable.

## [4.7.0] – 2027-01-01

- Choose the automatic night schedule scope in **Radiator valves** or night settings. **Valves only** changes selected radiator targets. **Whole house** adjusts only the house target or heating water offset, depending on heat pump regulation. **Combined** preserves the previous behavior and controls both.

## [4.6.0] – 2027-01-01

- Manage radiator valves and their device controls, opt individual rooms into the shared night schedule and set night minima for rooms with a daytime minimum.

## [4.5.0] – 2027-01-01

- Night setback settings now include separate minimum temperatures for the bedroom and children’s room. Leave blank to use the daytime minimum. The house setback ends early if the same room stays below its minimum for 15 minutes. Radiator targets stay unchanged.

## [4.4.0] – 2026-12-28

- Add vacation trip scheduling, room recovery estimates, and optional hot water boost pause and preheat in the Home Assistant sidebar.

## [4.3.12] – 2026-12-28

- Let users choose the preferred thermometer in each room while keeping the other thermometers in fallback order.

## [4.3.11] – 2026-12-28

- Request window verification after 20 minutes in winter mode, with an action to mute alerts for the current opening.

## [4.3.10] – 2026-12-28

- Ask for a physical check after a window or door sensor reports a long opening during the heating season.

## [4.3.9] – 2026-12-28

- List assigned sensors by room, with inline options to add or replace a thermometer, valve or window contact.

## [4.3.8] – 2026-12-28

- Refresh saved device assignments automatically in the web app and Home Assistant sidebar.

## [4.3.7] – 2026-12-28

- Assign Home Assistant thermometers, valves and window contacts to rooms from the web app or Home Assistant sidebar.

## [4.3.6] – 2026-12-28

- Expand Home Assistant sidebar history to temperatures, room sensors and compressor data for 24 hours or seven days. Update the integration alongside the server to use these views.

## [4.3.5] – 2026-12-28

- Open the full heating message directly from its push notification, including weekly summaries and recommendations.

## [4.3.4] – 2026-12-28

- Record verified morning radiator restores across restarts. Add stricter energy matching, an offline cycle-warning variant, and historical comfort-curve suggestions.

## [4.3.3] – 2026-12-28

- Add read-only morning restore audits, paired energy differences, a cycle trend replay, and a historical comfort review.

## [4.3.0] – 2026-12-27

- The Home Assistant sidebar API provides hourly water temperature history and night schedule status.

## [4.2.2] – 2026-12-27

- The Home Assistant integration can read and update night scheduling and Away settings through the authenticated integration API.

## [4.2.1] – 2026-12-27

- Settings are grouped by task. Short-cycle analysis now reports missed restarts and the fraction detected.

## [4.2.0] – 2026-12-27

- Analytics groups panels by task.
- The offline simulator covers radiators, underfloor and mixed heating.
- Optional NASA zone readings are available in the web application and Home Assistant.

## [4.1.0] – 2026-12-27

- Analytics shows the observed heating curve and its holdout error.
- The daily timeline shows historical short-cycle warnings.
- The NASA inventory shows reading availability and candidates for dual-zone installations.

## [4.0.0] – 2026-12-27

Adds optional building data, heating zones, manifold sensors, read-only analysis and an offline simulation. [Setup guide](docs/HOME.md).

## [3.3.0] – 2026-12-27

- Night setback gains an automatic schedule. Bedroom and child-room radiator valves receive lower heating targets through Home Assistant, then restore prior values when unchanged by the user. Water-temperature setbacks are capped and pause when a room falls below its profile minimum. Timings use server local time.

## [3.2.1] – 2026-12-27

- Adds compressor start timelines and breakdowns to analytics and learning.

## [3.2.0] – 2026-12-27

- Analytics now show radiator valves, setting changes, night comparisons, and compressor starts in relation to defrost. Adds current and 15-minute frost risk estimates and measured-temperature-based night advice. See [data sources and methodology](docs/RADIATORS.md).

## [3.1.0] – 2026-12-26

- Adds [24-hour heating prediction](docs/PREDICTION.md), hourly learning, proposal history, and preview without applying changes. Adds optional automatic room-target correction, disabled by default, write verification, simulation separation, and retry for unconfirmed DHW target restoration.

## [3.0.2] – 2026-12-25

- See the [30-day Cloudflare Access sign-in guide for iPhone](docs/releases/v3.0.2.md). No control or firmware changes.

## [3.0.1] – 2026-12-23

- Adds up to five live HA temperature sensors per room, sensor priority, last-used display, and optional reference-room temperature via HA with age, range, and room checks. ESP remains the fallback. Fixes false outdated-firmware notices. See [upgrade and release notes](docs/releases/v3.0.1.md).

## [3.0.0] – 2026-12-18

- Adds energy balance, operating modes, DHW cost estimates, defrost details, measurement coverage, diagnostics, room response and heat-loss analysis, curve advice, configurable energy and weather sources, tested-version updates with backup and rollback. Fixes per-sensor receipt timestamps and NASA sensor invalidation after 180 seconds. Missing model catalog no longer blocks settings.

## [2.17.0] – 2026-12-15

- Adds administrator diagnostics for compressor frequency/current, pump, auxiliary heat, defrost, and other NASA telemetry. M5Stack exposes additional read-only NASA messages. NASA energy data is shown separately. Missing or stale fault codes display “no data.”

## [2.16.0] – 2026-11-23

- Adds ESP safe mode, valve-balancing assistant and log, Home Assistant MQTT entities and guarded controls, browser UI tests, and date-independent health tests.

## [2.15.0] – 2026-11-23

- Adds optional tariff-aware heating and DHW scheduling, night setback and learned morning warm-up, away mode, heat-pump health analysis, monthly/billing/season cost estimates, heating-season comparison, and app/version update details. Status uses collector samples for setback planning.

## [2.14.0] – 2026-11-22

- Adds automatic backup sensor for the control room, valve-balancing log with 24/48-hour evaluation, weekly control-sensor comparison, and GitHub release tags.

## [2.13.0] – 2026-11-22

- Adds control-sensor comparison, weekly heating summary, GitHub CI for Python and JavaScript checks, and ESPHome base/local wrapper separation. Monitor uses the selected room sensor and duplicate `riadiaca_prepnutia` definition is removed.

## [2.12.0] – 2026-11-22

- Adds firmware version notice, control-room mismatch warning and reconciliation, sensor outage/recovery alerts, control-room switch history in room charts, and safe `update.sh` rollback. Monitor comparison sensors now come from the profile.

## [2.11.0] – 2026-11-22

- Adds click-to-select control room in the administrator room card. Select options are matched by room and sensor name.

## [2.10.1] – 2026-11-21

- Fixes Home Assistant agent status after informational logs. Confirmed ESP room-target writes now appear immediately in metadata.

## [2.10.0] – 2026-11-21

- Adds a Claude MCP server with status, daily, and other application tools over Streamable HTTP.

## [2.9.0] – 2026-11-19

- Adds direct Zigbee2MQTT room temperature collection over the configured MQTT broker, with tests.

## [2.8.0] – 2026-11-16

- Adds DHW heating intervals to the AI agent context from three-way valve events, with operation tests and an intentionally updated Slovak snapshot.

## [2.7.0] – 2026-11-16

- Adds an operating-mode label beside the logo for heating, DHW, defrost, or idle, including elapsed time.

## [2.6.0] – 2026-11-16

- Adds 23 manufacturer-data heat-pump models, 54 total, with peak heating capacity tables. Values were script-extracted and spot-checked against PDFs. None except the previously verified model is field-verified.

## [2.5.0] – 2026-11-16

- Renames the app to Samsung Heat Pump AI Control across the web, PWA, and Home Assistant integration. Adds project support links and logo.

## [2.4.0] – 2026-11-16

- Adds English AI prompts and translated Home Assistant, scheduler, A/B, push, energy-panel, PWA, and manufacturer strings. Adds English documentation and the [Home Assistant integration repository](https://github.com/soso8782/samsung_heat_pump-ai-control-home-assistant-integration). UI_LANG=en now uses English prompts.

## [2.3.0] – 2026-11-16

- Adds server-side translation for API messages, statistics labels, alerts, and agent results. Agent prompts remain Slovak with a requested response language. Adds translation tests.

## [2.2.0] – 2026-11-15

- Adds Slovak and English web UI with language switch, browser-based default, locale files, and translation consistency tests. Server-generated AI and API text remains Slovak.

## [2.1.1] – 2026-11-15

- Adds a dashboard row showing heat-pump details from the profile, including model, type, output, phases, refrigerant, heating type, and DHW.

## [2.1.0] – 2026-11-15

- Adds 25 manufacturer-data models and model documentation. Fixes hourly SQL formatting for extra room temperatures. Skips default-profile test when a local profile exists.

## [2.0.0] – 2026-11-15

- Adds installation profile and administrator “Device and home” setup wizard, profile APIs, model library, and ESPHome template with setup guide. Includes Samsung EHS peak-capacity tables, with only AE120JXEDGH field-verified.

## [1.0.0] – 2026-11-15

- Initial release.
