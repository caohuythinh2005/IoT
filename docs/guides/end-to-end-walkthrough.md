# End-to-end walkthrough

A complete deposit and pickup with the PC simulator, driven by hand. It shows every message the
system depends on, without Wokwi or hardware.

## 1. Start the services

```bash
tools/dev.sh setup                                      # once
tools/dev.sh host                                       # build the PC simulator
docker compose -f simulation/bridge/compose.yaml up -d  # broker, unless you run your own
tools/stack.sh --skip-firmware
tools/dev.sh sim                                        # separate terminal; leave it running
```

The `sim` terminal runs the C firmware on the PC, connected to the broker. It accepts one JSON action
per line and prints the LCD rows.

## 2. Sign in

Open `http://127.0.0.1:8000/docs`. `POST /api/v1/auth/login` with:

```json
{"username": "shipper", "password": "shipper123"}
```

Copy `access_token` into **Authorize**. (Or use the web app at `http://localhost:5173`.)

## 3. Request a deposit

`POST /api/v1/packages/deposit`:

```json
{"receiver_phone": "0987654321", "receiver_email": "recipient@example.com"}
```

Response `202` with `slot_id`, `shipment_id` and `command_id`. It contains no code and does not mean
the door opened.

## 4. Put the parcel in

In the `sim` terminal, one line at a time, replacing `1` with the returned `slot_id`:

```json
{"action":"sensor","locker":1,"closed":false}
{"action":"sensor","locker":1,"parcel":true}
{"action":"sensor","locker":1,"closed":true}
```

The device reports OCCUPIED. The backend generates the code and delivers it: printed as
`RECIPIENT DEMO DELIVERY` in the backend log with `DEMO_EMAIL=true`, or in the Mailpit inbox.

## 5. Collect the parcel

Type each digit as its own action, then `#`:

```json
{"action":"key","value":"1"}
{"action":"key","value":"#"}
```

After the grant the lock pulses. Open, remove the parcel, close:

```json
{"action":"sensor","locker":1,"closed":false}
{"action":"sensor","locker":1,"parcel":false}
{"action":"sensor","locker":1,"closed":true}
```

## 6. Check the result

| Call | Expect |
|---|---|
| `GET /api/v1/lockers` | The compartment is `EMPTY` |
| `GET /api/v1/packages/active` | The shipment is gone (completed) |
| `GET /api/v1/packages/commands/{command_id}` | The deposit command `accepted` |

Typing the same code again is denied: codes are single use.

## Postman

Import `backend/postman/smart_locker_postman_collection.json`. Send **Login (local demo shipper)** first;
it stores the token in a collection variable. Then **Request deposit (requires live device)** — the
simulator must be connected, because allocation needs a recent live snapshot. The remaining requests
read compartments, the command result and active shipments.

## Same flow, automated

`backend/tests/test_end_to_end.py` runs exactly this flow against a real loopback broker, the FastAPI
app and the compiled simulator, and also checks duplicate grants, event acknowledgement and code reuse.
It is part of `tools/dev.sh test`.
