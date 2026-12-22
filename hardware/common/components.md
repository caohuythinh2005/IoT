# Components mounted in the cabinet

Numbers match the round markers on the 3D model when "Lắp mạch" (show circuit) is on. Quantities are per
compartment where noted; items 4, 13, 14 and 15 scale with the compartment count. Sizes follow common
market parts: measure the real part before cutting holes.

| # | Component | Mounting position | Machining, notes |
|---|---|---|---|
| 1 | ESP32 DevKit V1 | Electrical bay, on the back panel | 4 × M3 brass standoffs, ~8 mm from the back panel |
| 2 | 12 V UPS module | Electrical bay, back panel | Switches to the battery on mains loss |
| 3 | LM2596 buck converter | Electrical bay, back panel | Set exactly 5 V with a meter before connecting the ESP32 and LCD |
| 4 | MOSFET module | Electrical bay, back panel | One per lock |
| 5 | Logic level shifter | Electrical bay, back panel | Connects 5 V parts to the 3.3 V ESP32 pins |
| 6 | 74HC165 on a soldered board | Electrical bay, back panel | Firmware reads door and package sensors through it; 8 inputs per IC (4 compartments) |
| 7 | 12 V 2.6 Ah battery | Electrical bay, on the floor near the door | Heaviest part, keep it low; ~134 × 67 × 64 mm |
| 8 | 12 V 5 A adapter | Outside the cabinet, into a DC jack on the back panel | ~Ø8 mm hole in the back panel for a panel-mount DC jack |
| 9 | 20×4 I2C LCD | Control panel, top | ~97 × 40 mm cut-out, 4 × M3 screws into the board behind |
| 10 | 4×4 membrane keypad | Control panel, below the LCD | Stuck on the front, ~20 × 3 mm slot for the ribbon cable |
| 11 | WS2812 LED | Control panel, below the keypad | Ø8 mm hole |
| 12 | Buzzer | Behind the control panel | A few Ø2 mm holes in front so the sound gets out |
| 13 | 12 V solenoid lock | Inside the right wall of the compartment, mid-door height | Latch hooks a strike bracket behind the door; hinges on the left edge |
| 14 | Magnetic door sensor | Under the compartment top, near the door edge | Magnet half on the door, gap under 10 mm |
| 15 | Infrared sensor (E18-D80NK) | Middle of the compartment top, facing down | Detects a package in the compartment |
