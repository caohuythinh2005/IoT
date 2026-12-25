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

From the parent workspace run `dev.bat setup`, `dev.bat broker`, then `dev.bat backend` in a separate terminal. Start `dev.bat sim` in a third terminal. Swagger is http://127.0.0.1:8000/docs.

Build the C simulator first with `dev.bat host`. For Postman, import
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

Copy `.env.example` to `.env` if you need overrides. The configured device is `smart-locker-01`, local MQTT port is 1883. Run one worker. Local recipient demo output is enabled by default; actual SMTP is only enabled with DEMO_EMAIL=false and your credentials.

## Run on Google Cloud Run

The root `Dockerfile` packages this backend; `.gcloudignore` keeps everything else, including secrets, out of the upload.
The settings of `.env.shared.local` go to Secret Manager and are mounted as a file. Run from the repository root, with
`REGION` close to the PostgreSQL server. First-time setup:

```bash
REGION=asia-south1
PROJECT=$(gcloud config get-value project)
SA=iam.gserviceaccount.com
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com secretmanager.googleapis.com
gcloud artifacts repositories create smart-locker --repository-format=docker --location=$REGION
gcloud iam service-accounts create smart-locker-build   # builds images
gcloud iam service-accounts create smart-locker-api     # runs the backend, reads only its own settings
gcloud projects add-iam-policy-binding $PROJECT --role=roles/run.builder --condition=None \
  --member="serviceAccount:smart-locker-build@$PROJECT.$SA"
gcloud secrets create locker-env --data-file=.env.shared.local
gcloud secrets add-iam-policy-binding locker-env --role=roles/secretmanager.secretAccessor \
  --member="serviceAccount:smart-locker-api@$PROJECT.$SA"
```

Build and deploy, with a new tag each time:

```bash
IMAGE=$REGION-docker.pkg.dev/$PROJECT/smart-locker/api:v2
cat > /tmp/cloudbuild.yaml <<EOF
steps: [{name: gcr.io/cloud-builders/docker, args: [build, -t, $IMAGE, .]}]
images: [$IMAGE]
serviceAccount: projects/$PROJECT/serviceAccounts/smart-locker-build@$PROJECT.$SA
options: {logging: CLOUD_LOGGING_ONLY}
EOF
gcloud builds submit . --config /tmp/cloudbuild.yaml
gcloud run deploy smart-locker-api --image $IMAGE --region $REGION --allow-unauthenticated \
  --service-account=smart-locker-api@$PROJECT.$SA \
  --min-instances=1 --max-instances=1 --no-cpu-throttling --memory=512Mi --port=8080 \
  --command="" --args="" \
  --set-secrets=/secrets/locker.env=locker-env:latest --set-env-vars=SHARED_ENV_FILE=/secrets/locker.env
```

Exactly one instance with its CPU always on keeps the MQTT connection open; it is billed around the clock. The image's
own start command refuses to run while an account has its default password (`python -m app.manage set-password <name>`);
the empty `--command` and `--args` make sure it is used. Clients use `https://<service URL>/api/v1`:
`VITE_API_BASE_URL` in `web/.env.local` for the web app, `-PapiBaseUrl=...` for Android. Stop paying with
`gcloud run services delete smart-locker-api --region $REGION`.

[Integration guide](../docs/guides/end-to-end-walkthrough.md) documents API behavior changes, physical confirmation, single-use codes, local accounts, operator reconciliation and migration. [MQTT contract](../connectivity/contracts/mqtt-protocol.md) is the shared source of truth.

Old SQLAlchemy PackageRecord and SecurityState tables are preserved for data compatibility but are not used by the new authorization path. Do not migrate old plaintext codes by copying them into the new ledger. Back up `data/device.sqlite3` together with `data/device.key`.
