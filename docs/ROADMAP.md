# Development plan

| Stage | Acceptance check | Status |
| --- | --- | --- |
| Preserve existing installations | Old profiles validate without a house section and the radiator night tests pass | Implemented |
| Describe the building and zones | Round-trip optional fields, reject duplicate circuits and show HA suggestions | Implemented |
| Observe floor and mixed circuits | Show measurements, descriptive room trends and configured limits without actuator writes | Implemented |
| Integrate Home Assistant | Discover extra sensors when the server supplies the optional home summary | Implemented |
| Validate actual floor response | Compare observed heat-up and cool-down periods with a real installation and document uncertainty | Pending field data |
| Predict solar effects and coordinate circuits | Validate predictions against held-out days, verify flow protection and retain independent manual control | Planned |
| Enable floor actuator control | Require installation-specific checks and explicit opt-in after observation and advisory stages | Planned |

## Analysis in 4.1

Analytics includes an observed heating curve, historical short-cycle warnings and a NASA reading inventory. The curve summarizes past water targets by outdoor temperature. Its holdout error measures how well the fit reproduces historical targets. Comfort-based corrections require separate validation. The warning history compares signals made from contemporaneous telemetry against later short restarts. The inventory reports the availability of readings collected by the existing bridge. A missing reading alone cannot identify the hardware capability.

## Delivered in 4.2

- Organized Analytics around daily operation, heating analysis and available measurements.
- Extended the offline simulator with radiator, underfloor and mixed profiles, including sensor loss and schedule changes.
- Added optional NASA telemetry for each configured zone in the web app and Home Assistant.

## Analysis in 4.2.1

The timeline reports detected and missed short restarts separately from warning outcomes. A restart enters the detection-rate denominator only when its full preceding 30-minute input window is present within the selected day. A restart counts once even if multiple warnings precede it.

## Observational validation

Run `python3 compare_ai_modes.py --room jedalen` from the server installation, using the configured reference-room column. The report matches complete days in each mode by outdoor temperature, room temperature, room-to-target deviation and observed DHW time. The matched energy difference remains observational.

Run `python3 replay_cycle_risk.py --days 28` to compare fixed warning rules on earlier days and the last seven completed days. `offline_validation.py --help` describes how to score a separately exported comfort prediction. These scripts do not change heating settings.

Use `restore_audit.py` to check observed radiator targets after a scheduled return. For an older night, provide verified pre-night targets with `--expected`. A history observation by itself cannot identify who changed the target. Use `comfort_curve_review.py --help` to compare a proposed water curve with historical water targets and report measured comfort on the same chronological holdout. The report cannot infer the comfort outcome of a curve that was never run.
