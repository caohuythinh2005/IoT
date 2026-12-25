# System overview

## Four layers

```mermaid
flowchart LR
  subgraph Device["1 · Device (cabinet)"]
    sensors["Door switches<br/>infrared parcel sensors"] --> sr["74HC165<br/>shift register"]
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
    broker["MQTT broker"]
    api["FastAPI backend"]
    db[("SQLite ×2 or PostgreSQL<br/>application · device")]
    smtp["SMTP<br/>Mailpit (dev) · Gmail"]
    broker <--> api
    api --> db
    api --> smtp
  end
  subgraph Apps["4 · Applications"]
    web["Web app<br/>React + TS"]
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
| Device ↔ backend | MQTT 3.1.1, JSON schema v4 | TLS on port 8883 in deployment, plain TCP on 1883 for local development. Topic prefix `locker/<device_id>`; see the [MQTT contract](../../connectivity/contracts/mqtt-protocol.md) |
| Web, Android ↔ backend | HTTP REST, JWT bearer token | HTTPS in deployment. See the [REST API](../interfaces/rest-api.md) |
| Backend → recipient | SMTP with STARTTLS | Mailpit during development |

## Deposit and pickup sequence

```mermaid
sequenceDiagram
  autonumber
  actor S as Shipper
  participant W as Web / Android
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
keypad is blocked for 120 s. Everything else that can go wrong: [exception handling](exception-handling.md).

## Cloud deployment

Used for the runs of the real cabinet on 25 December 2026.

| Part | Runs on |
|---|---|
| Backend | One Google Cloud Run instance with its CPU always on ([how to deploy](../operations/google-cloud.md)) |
| Settings and secrets | Google Secret Manager, mounted as a file |
| Database | Managed PostgreSQL (Aiven) for the application tables and the device ledger |
| MQTT broker | EMQX Serverless, TLS on port 8883 |
| Email | Gmail SMTP |
| Web app | A developer's computer, calling the cloud API |

## Development deployment

| Process | Address | Started by |
|---|---|---|
| MQTT broker (external) | `MQTT_BROKER_HOST` / `MQTT_BROKER_PORT` | Not part of the repository |
| Mailpit | SMTP `127.0.0.1:1025`, inbox `http://127.0.0.1:8025` | `connectivity/mail/mailpit.sh` or `tools/stack.sh` |
| Backend | `http://127.0.0.1:8000`, Swagger at `/docs` | `tools/dev.sh backend` or `tools/stack.sh` |
| Web | `http://localhost:5173` | `npm run dev` in `web/` or `tools/stack.sh` |
| Device | Wokwi (`simulation/wokwi/`, broker via `host.wokwi.internal:1883`), the PC simulator, or the real board | VS Code Wokwi, `tools/dev.sh sim`, `firmware/build.sh flash` |

What must change before real use: [deployment checklist](../operations/deployment-checklist.md).
