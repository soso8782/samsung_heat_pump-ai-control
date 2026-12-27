# 24-hour heating simulation

The House Model section contains an hourly plan, a comparison with a model thermostat, and a chart of the latest 48 validation samples. The power plan is not sent to ESP. Optional automation can temporarily adjust a room target. The existing agent and DHW scheduler continue to follow their own configuration. Their write operations are active when the code is deployed.

## Predictive control

In the Agent panel overview, press **What would it do now?** The preview does not control the heat pump, even when automation is enabled. It shows the measurement, estimate at the end of the current hour, planned power, and suggested target change. History retains the latest 168 events, including target restoration. An immediate preview does not modify this history.

In Advise-only and Control modes, the model is recalculated hourly from measured temperatures, outdoor weather, and delivered heat. If regression produces a physically reversed result, medians from stable heating and warm-up are used. Automation does not act when the response cannot be determined. The user sets the comfort target.

The **Enable automation** button is available only in Control mode and outside DRY_RUN. Until the end of the hour, it can shift the target by ±0.5 °C when the predicted deviation exceeds 0.25 °C, subject to planned power and current temperature. It also checks prediction error, heat-pump state, season, open windows, and conflicts with other plans. An unknown error code blocks the change. When disabled or when the hour ends, the original target is restored at the next check unless someone changed it. After a communications outage, restoration may wait for the connection to return. Leaving Control mode disables automation.

## Inputs

- The application reads up to 60 days of statistics. It needs the latest completed hour, room target, at least 48 usable hourly transitions, and 12 hours with power of at least 0.1 kW. During learning it excludes hours with DHW heating, defrost, or insufficient coverage.
- Weather uses the existing Open-Meteo forecast for LAT and LON. If any hour is missing, the plan is not shown. On first opening, loading the model may wait for the forecast.
- Price comes from the application's tariff and `TARIFA_VT_INTERVALY` times. Unknown intervals use a weighted average. Fixed fees are excluded.
- An optional `plan_forecast.json` file beside `model_domu.py` can supplement or replace hourly inputs. The key is the hour's start time in Unix seconds. An example entry is `{"1800000000":{"outdoor":4.5,"price":0.16}}`. Use current timestamps for the 24 hours starting at the current hour. Temperature is in °C and price must be non-negative in €/kWh. All heat-pump consumption is treated as grid import.

## Interpretation

The linear model estimates reference-room temperature from its previous temperature, weather, and delivered heat. Planned COP is averaged from similar outdoor temperatures and estimated when data is missing. The plan compares four power levels derived from the 95th percentile of measurements. It accounts for grid-import price, deviation from target, and transitions between zero and nonzero power. Hourly transitions are only an approximate indicator of cycling.

The comparison thermostat uses a ±0.25 °C band. Simulated cost differences do not guarantee equal comfort. MAE is a one-step backtest on the last 20% of transitions using historical inputs. It does not represent accuracy over the full 24 hours. The model does not account for all internal and solar gains, wind, or hydraulics. Do not use the results as direct device commands.
