# Smart Locker workspace

Two independently built projects share the [schema-v4 MQTT contract](docs/mqtt-protocol.md).

- `firmware/`: portable C11 core, ESP32 adapters, CMake, Wokwi, host simulator and firmware tests.
- `backend/`: FastAPI, account management, transactional pickup authorization, recipient delivery and MQTT device gateway.
- `docs/`: shared architecture, protocol and integration guide.
- `tools/`: Windows development launcher and loopback-only MQTT broker.
- `.tools/`: ignored local compiler/SDK cache, retained at its existing path.

The workspace root is the only Git repository; `backend/` and `firmware/` are
ordinary directories tracked from this root.

## How the system connects

The browser or Postman calls the FastAPI backend over HTTP. The backend and the
device exchange JSON messages through an MQTT broker using the project's
schema-v4 topic contract. `schema_version: 4` names the application payload
format; it is not the MQTT protocol version. The PC simulator runs the same C
device logic as the ESP32 build and connects through a Python MQTT bridge.

The local broker listens only on `127.0.0.1:1883` and allows anonymous clients
for development. A deployment needs broker authentication, per-device topic ACLs,
verified TLS, private keys, and non-demo accounts and delivery settings.

## Windows

Open PowerShell in the workspace root:

```powershell
.\dev.bat setup       # Install backend and local test dependencies
.\dev.bat host        # Build the actual C simulator
.\dev.bat test        # Firmware tests + backend unit tests + HTTP/MQTT/C integration
.\dev.bat firmware    # Build ESP32 and stage Wokwi images
```

For an interactive integrated system, first run `dev.bat setup` and `dev.bat host`.
Then use three separate PowerShell terminals in the workspace root:

```powershell
.\dev.bat broker      # Terminal 1, localhost:1883; no Docker required
.\dev.bat backend     # Terminal 2, http://127.0.0.1:8000/docs
.\dev.bat sim         # Terminal 3, real C firmware over MQTT
```

### Send requests with Postman

Import `backend/postman/smart_locker_postman_collection.json`. It contains the
local base URL, login request, bearer token variable, deposit request, and status
requests. Run **Login (local demo shipper)** first, then **Request deposit**.
The login test stores the returned token in the collection variable. Keep the
broker, backend, and simulator running while sending the deposit request.

For a manual request, POST `http://127.0.0.1:8000/api/v1/auth/login` with a raw
JSON body `{"username":"shipper","password":"shipper123"}`. Copy `access_token`
into Postman's **Authorization > Bearer Token** for POST
`http://127.0.0.1:8000/api/v1/packages/deposit` with a raw JSON body such as
`{"receiver_phone":"0987654321","receiver_email":"recipient@example.com"}`.
The deposit returns HTTP 202 and a `slot_id`; the pickup code is delivered only
after the simulator reports a physically occupied compartment. See the
[step-by-step walkthrough](docs/integration.md) for sensor and keypad input.

### Validation pipeline

`dev.bat test` builds the host device and runs firmware and backend tests.
`firmware/build.bat pipeline` performs a clean host configure/build/test, builds
the ESP32 image, stages Wokwi artifacts, and verifies their paths, sizes, and
hashes. The report and logs are under `firmware/build/validation/`. Local MQTT
integration tests need permission to open loopback sockets.

The default identity is `smart-locker-01`. Demo recipient delivery prints to the backend terminal; real email requires explicit configuration. New test databases seed local accounts `shipper/shipper123` and `admin/admin123`; replace these and the JWT secret before deployment.

See [the integration walkthrough](docs/integration.md) for deposit, keypad and sensor actions, Wokwi setup, API compatibility and migration.

Standalone firmware instructions: [firmware/README.md](firmware/README.md).
Backend instructions: [backend/README.md](backend/README.md).
