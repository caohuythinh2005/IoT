# Deployment checklist

The development setup is deliberately open. Everything below must be done before the locker is used
by anyone outside the team. How to deploy the backend: [Google Cloud deployment](google-cloud.md).

## Broker

- [ ] Run a production broker (for example Mosquitto or a managed one such as EMQX Serverless). It must support shared
      subscriptions if several backends run.
- [ ] TLS on port 8883 with a certificate the device verifies; backend `MQTT_TLS=true`, `MQTT_CA_FILE`.
- [ ] One account per device and one for the backend (`MQTT_USERNAME`, `MQTT_PASSWORD`).
- [ ] ACLs: the device may publish only `locker/<id>/{state,events,auth_request,ack,online}` and read only
      `locker/<id>/{event_ack,auth_response,command}`; only the backend may publish commands and
      responses.
- [ ] Anonymous access disabled.

## Backend

- [ ] Random `SECRET_KEY` from the environment.
- [ ] Seeded `shipper` and `admin` accounts removed or given strong passwords.
- [ ] Served behind HTTPS (reverse proxy); CORS set to the real web origin (`backend/app/main.py`
      allows only `localhost`).
- [ ] Exactly one Uvicorn worker per backend; more than one backend only with PostgreSQL and `MQTT_SHARED_GROUP`.
- [x] `GET /lockers` and `GET /lockers/{id}` require authentication.
- [ ] `DEMO_EMAIL=false` with a real SMTP account (Gmail app password or a transactional provider).
- [ ] `DEVICE_DEMO_DEPOSIT=false`.
- [ ] `ADMIN_EMAIL` set to a mailbox that someone reads; security alerts go there.
- [ ] Encrypted backups of the database together with `device.key` ([what to back up](data-and-migration.md#what-to-back-up)).

## Device

- [ ] Real-board image from `firmware/` (no Wokwi profile); `demo_mode` false.
- [ ] Wi-Fi and broker credentials provisioned over serial, not compiled in.
- [ ] `mqtt_uri` uses `mqtts://` to the production broker.
- [ ] Watchdog, reconnect and NTP behaviour verified on the board.
- [ ] [Acceptance tests](../testing/acceptance-tests.md) NFR1–NFR5 passed.

## Web

- [ ] `npm run build`; static files served over HTTPS.
- [ ] `VITE_API_BASE_URL` points to the production API.

## Operations

- [ ] Backup power installed and tested, or its absence accepted: without it the cabinet stops in a power cut.
- [ ] Someone is responsible for [reconciliation](data-and-migration.md#operator-reconciliation) and
      for compartments in FAULT.
