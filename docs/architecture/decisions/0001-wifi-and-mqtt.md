# 0001. Wi-Fi and MQTT between the locker and the server

- Status: Accepted
- Date: 2026-11

## Context

The locker is fixed in a building with mains power and Wi-Fi. The server must push commands to it
immediately (open for a shipper, emergency open), and the locker sends many small messages: state,
events, acknowledgements, online status, authorization requests.

| Link | Range | Power | Downlink | Extra hardware |
|---|---|---|---|---|
| **Wi-Fi** | In-building (5–30 m from an AP) | Higher, but mains-powered | Persistent connection, immediate | None (built into ESP32) |
| BLE | Short, local | Low | Needs a phone or gateway | BLE–Internet gateway |
| LoRaWAN | Kilometres | Low | Class A waits for a receive window | Module, gateway, network server |

| Protocol | Model | Commands to the device | Overhead | Reliability |
|---|---|---|---|---|
| **MQTT** | Publish/subscribe through a broker | Pushed over the open TCP connection | Header from 2 bytes | QoS 0/1/2, retained messages, last will |
| HTTP | Request/response | Device must poll | Hundreds of bytes | Built by hand |
| CoAP | Request/response over UDP | Device acts as server, hard behind NAT | 4 bytes | Confirmable messages |

## Decision

Use the ESP32's built-in Wi-Fi and MQTT with a versioned JSON schema (now v4), topics under
`locker/<device_id>/`, and a Mosquitto-compatible broker. Plan TLS on port 8883.

## Consequences

- No extra radio module; commands arrive immediately.
- Retained state and last will give online/offline status for free.
- The broker becomes a component to secure (accounts, ACLs, TLS) and to keep available.
- Payloads are JSON (100–300 bytes): readable and easy to test, larger than a binary format.
