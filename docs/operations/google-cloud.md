# Google Cloud deployment

The backend runs as a container on Cloud Run. The database, the broker and email are external services, so Google Cloud
holds only the image, the settings and the running service.

```mermaid
flowchart LR
  repo["Repository<br/>Dockerfile"] -- "Cloud Build" --> image["Artifact Registry<br/>smart-locker/api"]
  image --> run["Cloud Run<br/>smart-locker-api"]
  secret["Secret Manager<br/>locker-env"] -- "mounted file" --> run
  apps["Web, Android"] -- HTTPS --> run
  run --> db[("PostgreSQL")]
  run <-- "MQTT / TLS" --> broker["MQTT broker"]
  run -- SMTP --> mail["Gmail"]
```

| Resource | Name | Purpose |
|---|---|---|
| Artifact Registry repository | `smart-locker` | Backend images |
| Secret | `locker-env` | Content of `.env.shared.local` |
| Service account | `smart-locker-build` | Builds images |
| Service account | `smart-locker-api` | Runs the backend; reads only its own secret |
| Cloud Run service | `smart-locker-api` | The API |

`.gcloudignore` and `.dockerignore` allow only the backend source and `config/cabinet.json` into the upload, so local
secrets never leave the computer that way.

## Before you start

1. A Google Cloud project with billing, and the [gcloud CLI](https://cloud.google.com/sdk/docs/install) signed in
   (`gcloud auth login`, `gcloud config set project <project ID>`).
2. `.env.shared.local` in the repository root, made from
   [`.env.shared.local.example`](../../.env.shared.local.example). See
   [configuration](../guides/configuration.md#shared-settings-file).
3. New passwords for the seeded accounts, stored in the shared database:

   ```bash
   cd backend
   .venv/bin/python -m app.manage set-password admin
   .venv/bin/python -m app.manage set-password shipper
   ```

Run the remaining commands from the repository root, in one Bash terminal. Choose a region close to the database.

```bash
REGION=asia-south1
PROJECT=$(gcloud config get-value project)
SA=iam.gserviceaccount.com
```

## First-time setup

```bash
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com \
  secretmanager.googleapis.com
gcloud artifacts repositories create smart-locker --repository-format=docker --location=$REGION
gcloud iam service-accounts create smart-locker-build
gcloud iam service-accounts create smart-locker-api
gcloud projects add-iam-policy-binding $PROJECT --role=roles/run.builder --condition=None \
  --member="serviceAccount:smart-locker-build@$PROJECT.$SA"
gcloud secrets create locker-env --data-file=.env.shared.local
gcloud secrets add-iam-policy-binding locker-env --role=roles/secretmanager.secretAccessor \
  --member="serviceAccount:smart-locker-api@$PROJECT.$SA"
```

## Build and deploy

Use a new tag each time.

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

- **One instance, CPU always on.** The process holds the MQTT connection, so it must not be paused between requests or
  duplicated.
- **`--allow-unauthenticated`** lets the apps reach the API. The API itself still requires a login.
- **Empty `--command` and `--args`** keep the start command of the image, which refuses to run while an account has its
  default password or `SECRET_KEY` is unchanged.

## Check

```bash
URL=$(gcloud run services describe smart-locker-api --region $REGION --format='value(status.url)')
curl -s $URL/                                   # "mqtt_connected": true
tools/token.sh shipper --api $URL/api/v1        # asks for the password and prints a token
```

Then point the applications at `$URL/api/v1`:

| Application | How |
|---|---|
| Web | `tools/web.sh $URL/api/v1`, or `VITE_API_BASE_URL` in `web/.env.local` |
| Android | `./gradlew :app:installDebug -PapiBaseUrl=$URL/api/v1/` in `android/` (the final `/` is required) |

## Operate

| Task | Command |
|---|---|
| Read the log | `gcloud run services logs read smart-locker-api --region $REGION --limit 100` |
| Change a setting | Edit `.env.shared.local`, then `gcloud secrets versions add locker-env --data-file=.env.shared.local` and restart |
| Restart | `gcloud run services update smart-locker-api --region $REGION --update-env-vars=RESTARTED_AT=$(date +%s)` |
| List versions | `gcloud run revisions list --service smart-locker-api --region $REGION` |
| Roll back | `gcloud run services update-traffic smart-locker-api --region $REGION --to-revisions=<revision>=100` |
| Let a teammate deploy | `gcloud projects add-iam-policy-binding $PROJECT --role=roles/editor --condition=None --member=user:<email>` |

After a rollback, new deployments get no traffic until you run `update-traffic` with `--to-latest`. The editor role
covers the whole project: use a separate project if it also holds other work.

## Cost and removal

One always-on instance is billed around the clock, even without requests. Stop it when it is not needed:

```bash
gcloud run services delete smart-locker-api --region $REGION
```

The image, the secret and the database stay, so `gcloud run deploy` brings the service back. Before real use, go through
the [deployment checklist](deployment-checklist.md).
