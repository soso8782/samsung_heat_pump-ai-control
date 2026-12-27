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
