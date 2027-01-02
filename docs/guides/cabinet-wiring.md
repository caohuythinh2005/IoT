# Cabinet wiring

How the real one-compartment cabinet is wired, with the checks to make before power-on. The pin map and the
electrical rules are in [hardware interface](../interfaces/hardware-interface.md).

## Parts

| Part | Notes |
|---|---|
| ESP32 DevKit V1, 30 pins, WROOM-32 | WROVER modules use GPIO 16 and 17 for PSRAM and do not fit this pin map |
| LCD 20×4 with PCF8574 | I²C address `0x27`; for `0x3F` set `CONFIG_LOCKER_LCD_ADDRESS=63` |
| 4×4 membrane keypad | |
| 74HC165, DIP-16 | Supplied with 3.3 V |
| MC-38 magnetic switch | Closed circuit when the door is shut |
| FC-51 infrared sensor | Supplied with 3.3 V; output is **low** when it sees an object |
| 12 V, 0.6 A solenoid lock | Through an opto-isolated MOSFET module, 1N4007 across the coil |
| WS2812 LED, passive buzzer | |
| BSS138 level shifter, 4 channels | For the LCD I²C lines |
| 12 V 3 A adapter, 5.5×2.1 mm DC jack | The cabinet has no UPS or battery |
| 12 V splitter, 1 in 2 out | One branch to the buck module, one to the lock through the MOSFET module |
| LM2596S buck module, 9–36 V in, fixed 5 V 5 A out on 4 USB ports | |
| Breadboard, 30 cm jumper wires | 3.3 V and 5 V only |

## Power

```text
12 V adapter → DC jack → 1-to-2 splitter
   ├── LM2596 → 5.0 V → ESP32 VIN, LCD, WS2812, level shifter HV
   └── MOSFET module → 12 V lock (1N4007 in parallel, stripe to +)
ESP32 3V3 → 74HC165, FC-51, MC-38, buzzer, level shifter LV
All grounds are connected.
```

- Check that the LM2596S module gives 5.0 V with a meter **before** connecting the ESP32.
- Never bring 12 V onto the breadboard.
- ESP32 pins do not tolerate 5 V. Run the 74HC165 and the FC-51 from 3.3 V, and take the LCD I²C lines through the
  level shifter: the pull-ups on the LCD module go to 5 V.

## Sensors

### How the firmware reads them

`raw_sensors()` in `firmware/src/platform/esp32/board.c` latches the eight inputs with GPIO 16, then clocks eight bits
in with GPIO 17 and reads them on GPIO 34. The first bit is input H, the last is input A. For compartment `i`
(from 0), `door_closed = !bit[2i]` and `parcel_present = bit[2i+1]`.

The cabinet connects GPIO 34 to **pin 7** (inverted output) of the 74HC165, not to pin 9. The firmware then sees every
input inverted, which matches the MC-38 and FC-51 levels without extra transistors. Moving the wire to pin 9 reverses
both sensors.

### Shift register connections

| Input | Pin | Meaning | Connect to |
|---|---|---|---|
| A | 11 | Door 1 | MC-38 between A and 3.3 V; 10 kΩ from A to GND |
| B | 12 | Parcel 1 | FC-51 output |
| C, E, G | 13, 3, 5 | Doors 2–4 (unused) | GND |
| D, F, H | 14, 4, 6 | Parcels 2–4 (unused) | 3.3 V |

| Other pin | Connect to |
|---|---|
| 1 (SH/LD) | GPIO 16 |
| 2 (CLK) | GPIO 17 |
| 7 (inverted output) | GPIO 34 |
| 8 (GND), 10 (SER), 15 (CLK INH) | GND |
| 9 (output) | Leave open |
| 16 (VCC) | 3.3 V |

A broken door wire reads as an open door, which is the safe direction. Do not leave unused inputs floating.

### Check with a meter

Black probe on GND:

| Measure | Condition | Expected |
|---|---|---|
| Pin 16 | Powered | about 3.3 V |
| Pin 11 | Door shut | about 3.3 V |
| Pin 11 | Door open | about 0 V |
| Pin 12 | Object in front of the FC-51 | about 0 V |
| Pin 12 | No object | about 3.3 V |

With the broker running, `tools/check_door.py` and `tools/check_parcel.py` confirm the same through the firmware.

## Other peripherals

| Part | Connection | Behaviour |
|---|---|---|
| Keypad | Pins 1–8 from the left, cable pointing down: R1–R4, C1–C4 | Rows are pulled low in turn; columns use internal pull-ups |
| Lock | GPIO 4 → MOSFET signal input | High opens for `LOCKER_LOCK_MS` (3 s), with an independent cut-off timer |
| LED | GPIO 2 → 330 Ω → DIN | Green empty, blue occupied, red fault. If 3.3 V data is unreliable, use a level shifter channel |
| Buzzer | GPIO 15 → signal | Must be passive: driven with a 2 kHz PWM |

## Pins to avoid

- **EN**, **TX0**, **RX0**: reset, flashing and serial provisioning.
- **GPIO 12**: a strapping pin; the board does not boot if it is pulled high at reset.
- **GPIO 2** and **15** are also strapping pins. Check that the board still boots with the LED and buzzer connected.
- **GPIO 35, 36, 39** are free but input-only and have no internal pull-ups.
- **GPIO 5, 18, 19** are reserved for the locks of compartments 2–4.

After changing a pin, update `firmware/config/esp32/Kconfig.projbuild`, the
[pin map](../interfaces/hardware-interface.md#pin-map) and `simulation/wokwi/diagram.json` together.
