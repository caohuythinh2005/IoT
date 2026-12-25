# System overview

## Four layers

```mermaid
flowchart LR
  subgraph Device["1 · Device (cabinet)"]
    sensors["Door switches<br/>IR sensors E18-D80NK"] --> sr["74HC165<br/>shift register"]
    keypad["4×4 keypad"]
    esp["ESP32 DevKit V1"]
    sr --> esp
    keypad --> esp
    esp --> locks["MOSFET + 12 V locks"]
    esp --> ui["LCD 20×4 (I²C) · WS2812 LED · buzzer"]
  end
  subgraph Gateway["2 · Gateway"]
    router["Wi-Fi router / AP"]
  end
  subgraph Server["3 · Server"]
    broker["MQTT broker :1883"]
    api["FastAPI backend"]
    db[("SQLite ×2 or PostgreSQL<br/>application · device")]
    smtp["SMTP<br/>Mailpit (dev) · Gmail"]
    broker <--> api
    api --> db
    api --> smtp
  end
  subgraph Apps["4 · Applications"]
    web["Web console<br/>React + TS"]
    android["Android app<br/>Kotlin + Compose"]
    mail["Recipient email"]
  end
  esp <-- "Wi-Fi 802.11 b/g/n" --> router
  router <-- "MQTT, JSON schema v4" --> broker
  web <-- "HTTP REST + JWT" --> api
  android <-- "HTTP REST + JWT" --> api
  smtp --> mail
```

| Layer | Responsibility | Code |
|---|---|---|
| Device | Physical state, sensors, locks, keypad and LCD, lock timing, durable execution results | `firmware/` (board), `simulation/` (PC simulator, Wokwi) |
| Gateway | Forwards traffic between the device and the server; no application logic | — |
| Server | Accounts, compartment allocation, pickup codes, authorization, delivery, digital twin | `backend/`, `connectivity/` |
| Applications | Shipper and administrator user interfaces | `web/`, `android/` |

## Division of responsibility

The backend decides; the device acts and reports what physically happened.

| Concern | Owner |
|---|---|
| Recipients, shipments, code generation, validity, expiry, rate limits | Backend |
| Allocating a compartment | Backend, from a recent live telemetry snapshot |
| Verifying a typed code | Backend; the device never stores, compares or displays codes |
| Compartment state, sensor invariants, lock pulse timing | Device |
| Deciding that a parcel was deposited or collected | Device sensors; the backend acts on the reported state change |
| Durable record of executed commands | Device (NVS), so a retried command never opens a door twice |

## Protocols per hop

| Hop | Protocol | Notes |
|---|---|---|
| Sensors → ESP32 | GPIO through a 74HC165 (parallel-in, serial-out) | One IC reads 8 inputs: door and parcel for 4 compartments |
| Keypad → ESP32 | GPIO matrix scan | 5 ms scan period, 10 ms debounce |
| ESP32 → LCD | I²C through a PCF8574 | Address `0x27` |
| ESP32 → status LED | RMT | WS2812 |
| ESP32 ↔ router | Wi-Fi 2.4 GHz | |
| Device ↔ backend | MQTT over TCP, JSON schema v4 | Topic prefix `locker/<device_id>`; see the [MQTT contract](../../connectivity/contracts/mqtt-protocol.md) |
| Web ↔ backend | HTTP REST, JWT bearer token | See the [REST API](../interfaces/rest-api.md) |
| Backend → recipient | SMTP with STARTTLS | Mailpit during development |

## Deposit and pickup sequence

```mermaid
sequenceDiagram
  autonumber
  actor S as Shipper
  participant W as Web
  participant B as Backend
  participant L as Locker (ESP32)
  actor R as Recipient
  S->>W: Sign in, enter recipient phone and email
  W->>B: POST /packages/deposit
  B->>B: Pick an EMPTY compartment from a recent snapshot
  B->>L: /command deposit (locker N, shipment)
  B-->>W: 202 pending (slot, shipment, command)
  L->>L: Unlock N for 3 s
  S->>L: Put the parcel in, close the door
  L->>B: /events state_changed N → OCCUPIED
  B->>B: Generate code, store HMAC, expiry 24 h
  B->>R: Email with the code
  R->>L: Type code and #
  L->>B: /auth_request pickup (code)
  B->>B: Verify and reserve the code (single use)
  B->>L: /auth_response granted (locker N, shipment)
  L->>L: Save the result, then unlock N
  R->>L: Take the parcel, close the door
  L->>B: /events state_changed N → EMPTY
  B->>B: Shipment completed
```

A wrong code is answered with `denied`. After 3 consecutive failures the answer is `locked` and the
keypad is blocked for 120 s.

## Development deployment

| Process | Address | Started by |
|---|---|---|
| MQTT broker (`connectivity/broker/local_broker.py`) | `127.0.0.1:1883` | `./dev.sh broker` or `./stack.sh` |
| Mailpit | SMTP `127.0.0.1:1025`, inbox `http://127.0.0.1:8025` | `connectivity/mail/mailpit.sh` or `./stack.sh` |
| Backend | `http://127.0.0.1:8000`, Swagger at `/docs` | `./dev.sh backend` or `./stack.sh` |
| Web | `http://localhost:5173` | `npm run dev` in `web/` or `./stack.sh` |
| Device | Wokwi (`simulation/wokwi/`, broker via `host.wokwi.internal:1883`), the PC simulator, or the real board | VS Code Wokwi, `./dev.sh sim`, `firmware/build.sh flash` |

What changes for a real deployment: [deployment checklist](../operations/deployment-checklist.md).
