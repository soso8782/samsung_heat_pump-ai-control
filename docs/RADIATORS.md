# Radiators and overnight operation

The administrator can find the panel under **Analytics**. Collection runs every two minutes in a separate agent thread. It uses the existing Home Assistant connection, history, and template-based current-state reads. It sends no commands to radiator valves or the heat pump. The summary is included in the existing AI agent's input during its normal calls. Agent modes and permissions are unchanged.

## Configuration

In `config.env`, optionally set `RADIATOR_WEATHER` (default `weather.domov`) and `RADIATOR_<ROOM_KEY>`, for example `RADIATOR_SPALNA=climate.spalna_radiator`. The default entity name is `climate.<room_key>_radiator`. The hallway is tracked in addition to profile rooms. Set `RADIATOR_TRACK=0` to stop collection. Restart the kurenie-agent service after changing settings.

The first import requests the previous seven days. The local `rad_history` table in `agent.db` retains 16 days. The panel shows the latest 30 changes from seven days and up to 14 nights. Summaries refresh about every 15 minutes. Past data may be missing depending on Home Assistant history availability. Actual valve opening is shown only from percentage attributes `valve_position`, `valve_opening_degree`, or `position_percent`. Flow is taken exclusively from measurements during heating.

## Calculations

- Night runs from 22:00 to 07:00 local time. At least 90% coverage is required for minutes with compressor frequency and defrost state. Minute samples are summed, so totals may differ slightly from hourly statistics. COP is calculated as total heat divided by total consumption over complete hours.
- A start requires a transition from 0 Hz to a positive value in adjacent minute samples. Starts within six minutes of defrost are counted separately. Pauses of 1 to 5 minutes are evaluated only outside DHW heating and defrost. This is a timing correlation. The cause of a pause is unknown without additional data.
- For a change at 00:27, 23:00–00:00 is compared with 01:00–02:00. An asterisk marks overlap with other changes. Weather and DHW may also affect the data.
- Comfort is the share of valid minutes when a room reached its configured minimum. Temperature and active-valve coverage must each reach 90%. Only a setting stable for at least 80% of those minutes is included. Nights within ±2 °C of the average outdoor temperature of the last evaluated night are considered. After observing two different settings, the lowest target at or above the minimum is shown if verified on at least three nights, each with at least 90% comfort. This does not establish energy savings.
- With a negative heat exchanger, risk is high below the dew point and medium up to 2 °C above it. The 15-minute outlook extends the temperature trend after 15 minutes of continuous heating, capped at 2 °C with unchanged humidity. This is an approximate estimate. Defrost is controlled by the heat pump.

## Optional automatic night schedule

The analytics panel is read-only. A separate setting under Night setback can lower selected radiator targets and adjust heating water. It requires the radiator profile and Control for that schedule. The preset starts at 22:00 and restores at 05:30 on weekdays and 06:00 at weekends, without preheating. The evening and morning use their respective calendar days. The original room keys are `spalna` and `detska`. Map them explicitly with `RADIATOR_SPALNA` and `RADIATOR_DETSKA` if the defaults do not match.

With room regulation disabled, the app requests a water offset reduction of up to 1 °C, bounded at −2 °C and by the firmware limit. In curve-shift mode the controller uses the reference-room target instead. Restoration depends on communication and preserves manual changes.

[Slovenský návod](RADIATORS.sk.md)

## Night minimum temperatures (Kúrenie 4.5.0+)

Night setback settings now include separate minimum temperatures for the bedroom and children’s room. Leave blank to use the daytime minimum. The house setback ends early if the same room stays below its minimum for 15 minutes. Radiator targets stay unchanged.

## Radiator valves (Kúrenie 4.6.0+, HA 2.14.0+)

In **Radiator valves** in the heating app or Home Assistant sidebar panel, select **Include in schedule**, enter a night target and save each valve. New valves start outside the schedule. Set the shared times and enable automatic control in Night settings. The schedule lowers targets in heating mode only. It leaves switched-off valves off. Morning restoration and removing a valve from the schedule respect manual changes. Room minima below the cards protect comfort even in rooms without valves.

Use **Live controls** for temperature and mode. **Device settings** shows supported options and readings from Home Assistant. Confirm each immediate command separately. Assign missing valves under Sensors or Devices. A device’s own program may override the shared schedule.

## Night schedule scope (Kúrenie 4.7.0+, HA 2.15.0+)

Choose the automatic night schedule scope in **Radiator valves** or night settings. **Valves only** changes selected radiator targets. **Whole house** adjusts only the house target or heating water offset, depending on heat pump regulation. **Combined** preserves the previous behavior and controls both.

Select Control and enable the automatic night schedule. Switching during the night restores the previous settings for controls leaving the schedule, unless changed manually. With automatic scheduling unchecked, the classic house setback applies. Vacation mode is independent.

## Radiators during ventilation

With heating server 4.9.0+ and integration 2.17.0+, open **Devices → room → Radiator during ventilation**. Assign a valve and an enabled contact first. Enable the rule for each room you want to control. In winter automatic control, an open contact lowers the heating target to 5 °C after 5 seconds by default. The timer starts when the controller sees the opening. Use direct MQTT for fast reporting. HA polling, network and valve response can add delay.

Closing the last window restores the applicable day or night target with no default delay. Both delays are adjustable from 0 to 600 seconds. Ignoring the last open contact bypasses the closing delay. Manual target changes take priority. A 5 °C target does not verify physical valve closure. Disable the valve’s own window detection if you want to use only contact sensors.
