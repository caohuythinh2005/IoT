# Board bring-up

Getting the firmware running on the physical ESP32 board for the first time. Command details are in
[`firmware/README.md`](../../firmware/README.md); wiring is in
[cabinet wiring](cabinet-wiring.md).

## Bare board first

Before wiring anything, check the board, Wi-Fi and MQTT with only the USB cable connected:
`cd firmware && PORT=/dev/ttyUSB0 ./build.sh smoke`. See the
[smoke test](../../firmware/tests/smoke/README.md).

## Before power

- [ ] LM2596 output set to 5.0 V with a meter, before connecting the ESP32 and LCD.
- [ ] 5 V parts reach ESP32 pins only through the level shifter.
- [ ] Flyback diode across each lock coil; MOSFET inputs on the lock GPIOs (4 for one compartment; then 5, 18, 19).
- [ ] 74HC165 supplied with 3.3 V, on GPIO 16 (load), 17 (clock), 34 (data); unused inputs tied to a defined level.
- [ ] Common ground between the 12 V and 5 V sides and the ESP32.

## Flash and observe

```bash
tools/dev.sh setup                 # once: PlatformIO toolchain
cd firmware
./build.sh test                # unit tests on the PC
PORT=/dev/ttyUSB0 ./build.sh flash
PORT=/dev/ttyUSB0 ./build.sh monitor
```

On Linux, add yourself to the `dialout` group if the port is not accessible.

Expected on the monitor: boot log, then the application start. The LCD shows the start screen. With no
Wi-Fi configured the device stays offline and waits for provisioning.

## Provision

1. `cp config/device.example.json config/device.local.json` (ignored by Git).
2. Set `ssid`, `password` and `mqtt_uri`: `mqtts://<host>:8883` with a user and password for a cloud broker, or the
   PC's LAN address, e.g. `mqtt://192.168.1.10:1883`.
   Keep `demo_mode` false unless you need keypad `A` deposits.
3. Close the monitor, then:

   ```bash
   python tools/provision.py --port /dev/ttyUSB0 --config config/device.local.json
   ```

4. The board needs a broker it can reach: a cloud broker, or one that listens on the LAN. The Mosquitto in
   `simulation/bridge/compose.yaml` listens on `127.0.0.1` only, so the board cannot use it as it is. Point the backend at the same one with `MQTT_BROKER_HOST`.

## Verify step by step

| Check | How | Pass |
|---|---|---|
| Keypad | Press every key; watch the LCD input | All 16 keys register once |
| Sensors | Open/close each door, insert/remove a parcel | Web app shows door and parcel changes within 5 s |
| Locks | Admin force-open from the web app | Correct lock clicks for 3 s, then relocks |
| Deposit | Web deposit, place parcel, close | Compartment OCCUPIED, email sent |
| Pickup | Type the code and `#` | Correct compartment opens; EMPTY after closing |
| Lockout | Three wrong codes | Keypad blocked 120 s, buzzer 5 s |

Then run the [acceptance tests](../testing/acceptance-tests.md).
