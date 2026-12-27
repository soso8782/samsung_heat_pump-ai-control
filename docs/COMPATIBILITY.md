# Samsung EHS integration options

The current bridge uses [Beormund's ESPHome NASA component](https://github.com/Beormund/esphome-samsung-nasa). Its F1/F2 telemetry and an MIM-B19N Modbus gateway are different interfaces. A shared physical signalling standard does not make the message formats interchangeable.

## What to check first

The [bridge configuration](../esphome/m5stack-tc.yaml) already includes flow (0x42E9), pump PWM (0x40C4), defrost state (0x402E) and de-icing progress (0x8061). Check coverage and timestamps before adding duplicate sensors.

For installations with two independently instrumented circuits, compare the [upstream NASA message table](https://github.com/Beormund/esphome-samsung-nasa/blob/ddf2e878ce18046c5e9fb97c335d832950c39e1a/README.md) with observations on the installed controller. Candidate read-only measurements include zone 1 and 2 outlet temperatures (0x42D8 and 0x42D9), second thermostat demand (0x406A) and the zone 2 water target (0x42D7). These are candidates, not a claim that a particular controller publishes them. A Samsung zone can feed multiple manifold loops. Never infer the floor surface temperature from the outlet alone.

## Other projects reviewed

| Project | Useful idea | Compatibility |
| --- | --- | --- |
| [mab-wien](https://github.com/mab-wien/home-assistant-samsung-ehs-control/tree/main/docs/nasa) | Compare field-setting readbacks, raw diagnostic traces and controller variants | Also uses the Beormund bridge |
| [Andy Harding](https://github.com/andyharding1983/ha-samsung-ehs) | Simulator, emitter-aware weather compensation, learned offsets, energy accounting during defrost | MIM-B19N hardware path |
| [StackOverflowEx](https://github.com/StackOverflowEx/Samsung-Modbus-Heatpump) | User-editable device templates and capability discovery | Modbus gateway. Message binding can write configuration |
| [Glyn Hudson](https://github.com/glynhudson/samsung-modbus-mim-b19n) | Small Gen 6 measurement example | MIM-B19N |
| [danhalson](https://github.com/danhalson/samsung-ashp-mqtt/blob/main/samsung-modbus.py) | Compare register mappings with the preceding example | The example writes binding registers. Do not treat it as a passive reader |
| [jotuera](https://github.com/jotuera/immergas-modbus-bms-nasa-opentherm-hub) | Separate protocol modules and restrict write operations | Designed for Immergas combinations, not a drop-in Samsung bridge |
| [omerfaruk-aran](https://github.com/omerfaruk-aran/esphome_samsung_hvac_bus) | Identify NASA versus non-NASA equipment before setup | Alternative ESPHome component with different configuration |
| [HeatpumpWeb](https://github.com/yo5ptd/HeatpumpWeb) | Small standalone monitoring interface | Arduino/Wemos prototype |

The review did not install another bus controller, copy external drivers or modify firmware. For a future hardware adapter, start with recorded data and compare units, timestamps and availability against a known instrument. Avoid multiple independent controllers writing the same setting.

### Optional zone readings

If the bridge already exposes a supported zone measurement, set its exact collector entity name (temperature readings must use °C) in `NASA_OPTIONAL_ENTITIES`. The app shows mapped readings under Analytics and shares them with the Home Assistant integration through its existing authenticated API. Values appear only while fresh. Unmapped zone measurements do not create Home Assistant entities.
