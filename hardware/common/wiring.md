# Power and wiring

This is the design for all variants. For the cabinet that was built, see
[cabinet wiring](../../docs/guides/cabinet-wiring.md).

```
Mains → 12 V 5 A adapter → DC jack (back panel) → 12 V UPS module ↔ 12 V 2.6 Ah battery
                                                     │
                              ┌──────────────────────┴─────────────────────┐
                              ▼                                            ▼
                     LM2596 → 5 V                               MOSFET ×N → 12 V lock ×N
                              │
          ESP32, I2C LCD (PCF8574), WS2812 LED, buzzer, E18-D80NK sensors
          Level shifter 3.3 V ↔ 5 V between the ESP32 and 5 V parts
          74HC165 collects door + infrared sensor inputs (8 inputs per IC = 4 compartments)
```

Wire colours: **red** 12 V power, **yellow** sensor signal, **blue** control panel.

ESP32 pin map: `firmware/include/ports/hardware.h` and `firmware/config/`.
Wokwi simulation diagram: `simulation/wokwi/diagram.json`.
