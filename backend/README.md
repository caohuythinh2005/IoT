# Smart Locker backend

FastAPI REST API plus the firmware schema-v4 MQTT gateway. This project is independently runnable; it does not import firmware simulator code to make authorization decisions.

```text
app/api/routers/       HTTP account, deposit, twin and admin endpoints
app/device/            Protocol validation, MQTT, handlers and transactional authorization
app/services/          Recipient delivery and compatibility MQTT import
app/db/                Existing account/twin database models
app/core/              Configuration and JWT/password handling
app/schemas/           HTTP request/response models
simulator/             Launcher for the actual C firmware MQTT bridge
tests/                 Authorization and HTTP/MQTT/C integration tests
postman/               Updated collection and generated OpenAPI
```

From the parent workspace run `tools\dev.bat setup`, set your MQTT broker in `backend/.env`, then `tools\dev.bat backend`. Start `tools\dev.bat sim` in a third terminal. Swagger is http://127.0.0.1:8000/docs.

Build the C simulator first with `tools\dev.bat host`. For Postman, import
`postman/smart_locker_postman_collection.json`, send **Login (local demo
shipper)**, then send **Request deposit (requires live device)**. The login
request saves the bearer token as a collection variable. The collection uses
the local API URL and does not require a Postman environment. Deposit returns
HTTP 202 and a pending command; complete the physical steps in the simulator
terminal as described in the [walkthrough](../docs/guides/end-to-end-walkthrough.md).

Alternatively, from this directory:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Copy `.env.example` to `.env` if you need overrides. To work with the shared, real locker, use
`.env.shared.local` in the repository root instead ([configuration](../docs/guides/configuration.md#shared-settings-file)). The configured device is `smart-locker-01`, local MQTT port is 1883. Run one worker. Local recipient demo output is enabled by default; actual SMTP is only enabled with DEMO_EMAIL=false and your credentials.

## Deployment

The root `Dockerfile` packages this backend. Setup, deployment and operation on Google Cloud Run:
[Google Cloud deployment](../docs/operations/google-cloud.md).

## Notes

[Integration guide](../docs/guides/end-to-end-walkthrough.md) documents API behavior changes, physical confirmation, single-use codes, local accounts, operator reconciliation and migration. [MQTT contract](../connectivity/contracts/mqtt-protocol.md) is the shared source of truth.

Old SQLAlchemy PackageRecord and SecurityState tables are preserved for data compatibility but are not used by the new authorization path. Do not migrate old plaintext codes by copying them into the new ledger. Back up `data/device.sqlite3` together with `data/device.key`.
