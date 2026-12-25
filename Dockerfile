# Backend image for a container host such as Google Cloud Run (see docs/operations/google-cloud.md).
FROM python:3.13-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
WORKDIR /srv/backend
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
# Same layout as the repository: the backend reads ../config/cabinet.json.
COPY config/cabinet.json /srv/config/cabinet.json
COPY backend/app app
RUN useradd --system locker && chown locker /srv/backend
USER locker
# One worker only: the process owns the MQTT client. Refuses to start with the default passwords.
CMD ["sh", "-c", "python -m app.manage check-network && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8080}"]
