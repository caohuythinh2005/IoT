# Android app (planned)

Plan:

- Kotlin + Jetpack Compose; open `android/` in Android Studio.
- Retrofit/OkHttp against the backend REST API, sharing JWT auth with the web app.
- Firebase Cloud Messaging for pickup codes and alerts.
- Shipper: deposit packages, scan order QR codes (CameraX + ML Kit).
- Recipient: view pickup code and order status.
- Admin: monitoring, emergency open.

The app talks to the backend only over REST: see `backend/API_DOCUMENTATION.md` and the generated
OpenAPI at `http://127.0.0.1:8000/docs` while the backend runs. Never commit signing keys
(`*.jks`, `*.keystore`), `local.properties` or a real `google-services.json`.
