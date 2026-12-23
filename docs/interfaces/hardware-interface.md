# Hardware interface

Electrical interface between the ESP32 and the cabinet. Mechanical design, cut lists and bills of
materials are in [`hardware/`](../../hardware/README.md).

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
| 74HC165 data (Q7) | `LOCKER_SENSOR_DATA` | 34 (input only) |
| Buzzer (LEDC PWM) | `LOCKER_BUZZER` | 15 |
| Status LED WS2812 (RMT) | `LOCKER_STATUS_LED` | 2 |
| LCD I²C SDA / SCL | `LOCKER_LCD_SDA` / `LOCKER_LCD_SCL` | 21 / 22 |
| LCD I²C address | `LOCKER_LCD_ADDRESS` | `0x27` |

Note: GPIO 2 and 15 are ESP32 strapping pins. Check boot behaviour on the real board with the LED and
buzzer connected.

## Inputs

- Each compartment has a magnetic door switch and an infrared parcel sensor (E18-D80NK). Their eight
  signals enter one 74HC165 and are read serially; one IC covers four compartments.
- E18-D80NK and other 5 V parts connect through a 3.3 V ↔ 5 V level shifter; ESP32 pins are not 5 V
  tolerant.
- Sensors are debounced for 40 ms in firmware.

## Outputs

- Each 12 V solenoid lock is switched by a MOSFET module driven from a 3.3 V GPIO. Add a flyback diode
  across each lock coil.
- The firmware pulses a lock for 3 s and enforces an independent hardware-timer cut-off.
- Only one lock is energised at a time.

## Power

```
Mains → 12 V 5 A adapter → 12 V UPS module ↔ 12 V 2.6 Ah battery
                              ├── MOSFET → 12 V locks
                              └── LM2596 → 5 V → ESP32, LCD, LED, buzzer, sensors
```

Set the LM2596 output to 5 V with a meter before connecting the ESP32. Wire colours and placement:
[`hardware/common/wiring.md`](../../hardware/common/wiring.md).
