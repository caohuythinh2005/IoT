"""FastAPI lifecycle; one worker owns this device's MQTT connection."""
import asyncio
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings
from app.db.init_db import init_db
from app.services.mqtt_service import mqtt_manager
from app.api.routers import auth, lockers, packages, admin, cabinet

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

@asynccontextmanager
async def lifespan(app):
    init_db()
    mqtt_manager.set_event_loop(asyncio.get_running_loop())
    mqtt_manager.start()
    try:
        yield
    finally:
        mqtt_manager.stop()
        if mqtt_manager.delivery_task:
            try:
                await mqtt_manager.delivery_task
            except asyncio.CancelledError:
                pass

app = FastAPI(title=settings.PROJECT_NAME, version="2.0.0", lifespan=lifespan,
              description="Smart Locker API with firmware schema-v4 integration")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:3000", "http://localhost:5173"],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for router in (auth.router, lockers.router, packages.router, admin.router, cabinet.router):
    app.include_router(router, prefix=settings.API_V1_STR)

@app.get("/")
def root():
    return {"status":"online", "mqtt_connected":mqtt_manager.client.is_connected(),
            "device_id":settings.DEFAULT_DEVICE_ID, "device_schema":4, "docs_url":"/docs"}
