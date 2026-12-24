"""FastAPI application entrypoint for Odisha Road Intelligence."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import get_logger, setup_logging
from app.database.mongodb import close_client, ensure_indexes, get_database
from app.services.websocket_manager import VALID_CHANNELS, ws_manager

logger = get_logger(__name__)

OPENAPI_TAGS = [
    {"name": "Health", "description": "Service and database health checks"},
    {"name": "Authentication", "description": "Admin and operator JWT authentication"},
    {"name": "Cameras", "description": "AI traffic camera registry and status"},
    {"name": "Vehicles", "description": "Vehicle detections, category counts, and occupancy"},
    {"name": "Traffic", "description": "Live traffic congestion and prediction records"},
    {"name": "Accidents", "description": "AI/test accident candidate verification workflow"},
    {"name": "Routes", "description": "Smart route planning and congestion-aware alternatives"},
    {"name": "Emergency", "description": "Simulated 108/112 emergency dispatch handoff"},
    {"name": "Analytics", "description": "Daily, weekly, incident, and camera analytics"},
]


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize logging, MongoDB indexes, and optional demo seed data."""
    setup_logging()
    try:
        db = get_database()
        ensure_indexes(db)
        if settings.SEED_DEMO_DATA:
            try:
                from app.database.seed import seed_demo_data

                seed_demo_data(db)
            except ImportError:
                logger.info("Demo seed module not available; skipping demo data seeding")
    except Exception as exc:
        logger.warning("Startup database initialization skipped/failed: %s", exc)

    yield
    close_client()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Backend API for Odisha Road Intelligence (AI Traffic, Accident Verification, and Emergency Desk).",
    openapi_tags=OPENAPI_TAGS,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
def health() -> dict[str, str]:
    """Lightweight liveness probe for Render (no database dependency)."""
    return {"status": "ok", "service": settings.APP_NAME, "version": settings.APP_VERSION}


@app.get("/", tags=["Health"])
def read_root() -> dict[str, str]:
    """Return basic service metadata."""
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX,
    }


async def _handle_websocket(websocket: WebSocket, channel: str) -> None:
    if channel.strip().lower() not in VALID_CHANNELS:
        await websocket.close(code=1008, reason=f"Invalid channel: {channel}")
        return

    normalized = await ws_manager.connect(websocket, channel)
    try:
        await ws_manager.send_personal_message(
            {
                "channel": normalized,
                "event_type": "connection.established",
                "payload": {"status": "connected", "channel": normalized},
            },
            websocket,
        )
        while True:
            text = await websocket.receive_text()
            if text.strip().lower() == "ping":
                await ws_manager.send_personal_message(
                    {"channel": normalized, "event_type": "pong", "payload": {}},
                    websocket,
                )
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, normalized)


@app.websocket(f"{settings.API_V1_PREFIX}/ws")
async def websocket_all_endpoint(websocket: WebSocket) -> None:
    """WebSocket stream subscribed to all telemetry and alert channels."""
    await _handle_websocket(websocket, "all")


@app.websocket(f"{settings.API_V1_PREFIX}/ws/{{channel}}")
async def websocket_channel_endpoint(websocket: WebSocket, channel: str) -> None:
    """WebSocket stream subscribed to a specific channel."""
    await _handle_websocket(websocket, channel)
