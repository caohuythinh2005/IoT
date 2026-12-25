# Introduction

## Problem

When a recipient is away, a courier has to wait, come back later or leave the parcel with a guard.
That wastes time and parcels get lost. Apartment lobbies, schools and office buildings already have
Wi-Fi and mains power, so an unattended parcel locker can take the parcel instead.

## Users

| User | Goal | How they use the system |
|---|---|---|
| Shipper | Drop a parcel once, without waiting | Signs in to the web or Android app, enters the recipient's phone and email; the system picks an empty compartment and unlocks it |
| Recipient | Collect the parcel at any time | Receives a one-time six-digit code by email and types it on the locker keypad |
| Administrator | Keep the locker running | Monitors every compartment in real time, opens a compartment in an emergency, reviews logs |

## Scope

In scope:

- A cabinet with one to four compartments, each with a solenoid lock, a door sensor and a parcel sensor,
  plus a keypad, a 20×4 LCD, a status LED and a buzzer, controlled by one ESP32. The cabinet that was built has
  one compartment.
- A backend that allocates compartments, issues and verifies pickup codes, delivers codes by email
  and keeps the digital twin of the locker.
- A web app and an Android app for shippers and administrators.
- Simulation of the device (host build and Wokwi) for development without hardware.

Out of scope for now: payments, multiple lockers per backend (see [decision 0003](../architecture/decisions/0003-single-device-backend.md)),
recipient-facing app, SMS delivery.

## How it works

1. A shipper requests a deposit in the web or Android app.
2. The backend chooses an empty compartment from the latest device telemetry and sends a deposit command
   over MQTT.
3. The locker unlocks that compartment. The shipper puts the parcel in and closes the door.
4. The door and parcel sensors confirm the parcel. Only then does the backend generate a six-digit code,
   store its keyed hash and email the code to the recipient.
5. The recipient types the code and `#` on the keypad. The locker sends an authorization request; the
   backend checks the code and answers with a grant bound to that compartment and shipment.
6. The locker unlocks. The recipient takes the parcel and closes the door; the sensors report the
   compartment empty and the backend marks the shipment completed. The code can never be used again.

See [system overview](../architecture/system-overview.md) for the sequence diagram.

## Technology

| Layer | Technology |
|---|---|
| Device | ESP32 DevKit V1, ESP-IDF 5.3, C11 |
| Transport | Wi-Fi 2.4 GHz, MQTT 3.1.1 (TLS in deployment) with a JSON schema (v4) |
| Server | Python, FastAPI, SQLAlchemy, SQLite or PostgreSQL, paho-mqtt, SMTP |
| Application | React 18, TypeScript, Vite, TanStack Query; Kotlin, Jetpack Compose (Android) |
| Simulation | Host (PC) build of the same C firmware, Wokwi |

## Project status

The complete deposit and pickup cycle runs on the real one-compartment cabinet, on the Wokwi simulator and
on the host simulator; an automated end-to-end test covers it. On 25 December 2026 the cabinet completed four
cycles with the backend on Google Cloud Run, MQTT over TLS, pickup codes sent through Gmail, and shipments
created from the web and Android apps. Not yet done: backup power, a test on a physical Android phone, and one
backend serving several lockers. The [requirements](requirements.md) page tracks the
status of each requirement, and [troubleshooting](../operations/troubleshooting.md) lists known issues.
