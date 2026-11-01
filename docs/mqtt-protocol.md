# MQTT contract - schema v4

Prefix: locker/<device_id>. Server authenticates devices and enforces per-device
broker ACLs. Production uses verified TLS. Plaintext localhost MQTT is for the
included simulation only. Never log auth_request payloads.

| Suffix | Direction | Retain | Meaning |
|---|---|---|---|
| /state | Device -> server | yes | Latest telemetry; may be stale |
| /events | Device -> server | no | Durable event with event_id |
| /event_ack | Server -> device | no | Event committed to server storage |
| /auth_request | Device -> server | no | Online deposit/pickup request |
| /auth_response | Server -> device | no | Correlated decision and bounded grant |
| /command | Server -> device | no | Privileged deposit/service/reset |
| /ack | Device -> server | no | Command result, not proof of parcel removal |
| /online | Device -> server | yes | Online / last-will status |

## Request (pickup)

```json
{"schema_version":4,"type":"access_request","device_id":"smart-locker-01","request_id":"0123456789abcdef0123456789abcdef","operation":"pickup","code":"123456","expires_at":1900000010}
```

Deposit uses operation=deposit and omits code. Device waits at most request_timeout_ms
(default 10000); non-retained retries every 2000 ms reuse the exact same request.
Requests are never placed in the persistent device event outbox. Server only accepts
request expiry in the next 30 seconds and checks the authenticated device identity.
The code is sensitive transport data, never telemetry/audit data.

## Successful response

```json
{"schema_version":4,"type":"access_response","device_id":"smart-locker-01","request_id":"0123456789abcdef0123456789abcdef","decision":"granted","id":"grant-unique-id","op":"pickup","locker":2,"shipment_id":"shipment-unique-id","expires_at":1900000010}
```

For a deposit grant op=deposit and locker=1..4; shipment is allocated by the server.
A privileged standalone deposit command has id/op/locker/shipment_id/expires_at and
contains no pickup code. admin_open/reset_empty require an explicit locker. A
standalone pickup command is rejected even when its JSON is otherwise valid.

Response decisions: granted, denied, locked (retry_after_ms in 1000..600000), full, or
unavailable. IDs/request IDs are at most 32 bytes; shipment IDs at most 48. Inbound
messages are at most 512 bytes. Retained commands/responses/ACKs are discarded.
Device requires UTC, future expiry at most 30 seconds away, a matching live request
and a safe local state. It commits its result before pulsing the lock. Identical
committed command IDs return the cached result with replay=true, without actuation.

## Outcomes and events

command_result includes id, result, locker, replay. Results include accepted,
rejected, stale_or_clock_unset, authorization_required, device_error, storage_error,
and invalid_command. Accepted means device accepted the operation, not that the
recipient has taken the parcel.

Event IDs are <device_id>:<monotonic_sequence>. Server commits before returning
{"event_id":"..."} on /event_ack. Device removes only the currently oldest matching
event. Events include state_changed, sensor_changed, unlock_requested,
unlock_pulse_ended, command_processed, otp_rejected and keypad lock/unlock.
state_changed carries from/to, locker, shipment_id and command_id. Receiving the
transition to EMPTY with the shipment identifies physical pickup completion.

Telemetry v4 contains physical state and pickup_ready, not OTP values or local
OTP lifetime. Server owns credential validity. LWT and retained snapshots can be
stale and do not authorize opening.
