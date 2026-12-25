# Hardware interface

Electrical interface between the ESP32 and the cabinet. Mechanical design, cut lists and bills of
materials are in [`hardware/`](../../hardware/README.md); the wiring of the real cabinet, with meter checks, is in
[cabinet wiring](../guides/cabinet-wiring.md).

The firmware supports up to four compartments. The cabinet that was built has one, uses an FC-51 parcel sensor instead
of the E18-D80NK of the original design, and has no UPS or battery.

## Pin map

Defaults from `firmware/config/esp32/Kconfig.projbuild`. They can be changed with `idf.py menuconfig`
(menu *Smart Locker*); the Wokwi diagram `simulation/wokwi/diagram.json` uses the same pins.

| Function | Kconfig | GPIO |
|---|---|---|
| Lock 1–4 (MOSFET gate) | `LOCKER_LOCK_1` … `LOCKER_LOCK_4` | 4, 5, 18, 19 |
| Keypad rows 1–4 | `LOCKER_ROW_1` … `LOCKER_ROW_4` | 13, 14, 27, 26 |
| Keypad columns 1–4 | `LOCKER_COL_1` … `LOCKER_COL_4` | 25, 33, 32, 23 |
| 74HC165 load (PL) | `LOCKER_SENSOR_LOAD` | 16 (RX2) |
| 74HC165 clock (CP) | `LOCKER_SENSOR_CLOCK` | 17 (TX2) |
| 74HC165 data | `LOCKER_SENSOR_DATA` | 34 (input only) |
| Buzzer (LEDC PWM) | `LOCKER_BUZZER` | 15 |
| Status LED WS2812 (RMT) | `LOCKER_STATUS_LED` | 2 |
| LCD I²C SDA / SCL | `LOCKER_LCD_SDA` / `LOCKER_LCD_SCL` | 21 / 22 |
| LCD I²C address | `LOCKER_LCD_ADDRESS` | `0x27` |

Note: GPIO 2 and 15 are ESP32 strapping pins. Check boot behaviour on the real board with the LED and
buzzer connected.

## Inputs

- Each compartment has a magnetic door switch and an infrared parcel sensor. Their signals enter one 74HC165 and
  are read serially; one IC covers four compartments.
- For compartment `i` (from 0) the firmware reads bit `2i` low as "door shut" and bit `2i+1` high as "parcel present".
  Wokwi feeds these levels through the normal output (pin 9). The real cabinet has inverted signals and uses the
  inverted output (pin 7).
- E18-D80NK and other 5 V parts connect through a 3.3 V ↔ 5 V level shifter; ESP32 pins are not 5 V
  tolerant.
- Both sensors are debounced for 40 ms. A parcel reading must also hold for 1–2 s before it counts
  ([rules](state-machines.md#compartment-device)).

## Outputs

- Each 12 V solenoid lock is switched by a MOSFET module driven from a 3.3 V GPIO. Add a flyback diode
  across each lock coil.
- The firmware pulses a lock for 3 s and enforces an independent hardware-timer cut-off.
- Only one lock is energised at a time.

## Power

```text
Mains → 12 V adapter ── (UPS module ↔ 12 V 2.6 Ah battery: designed, not installed)
                      ├── MOSFET → 12 V lock
                      └── LM2596 → 5 V → ESP32, LCD, LED
                                          └── ESP32 3.3 V → 74HC165, FC-51, door switch, buzzer
```

Set the LM2596 output to 5 V with a meter before connecting the ESP32. Wire colours and placement in the design:
[`hardware/common/wiring.md`](../../hardware/common/wiring.md).
