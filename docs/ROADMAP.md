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

## Next iteration

- Organize Analytics around daily operation, heating analysis and available measurements.
- Extend the offline simulator with radiator, underfloor and mixed profiles, including sensor loss and schedule changes.
- Show optional NASA telemetry for each configured zone in the web app and Home Assistant.
