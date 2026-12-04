"""CivicPredict FastAPI Application Entrypoint."""
import asyncio
import json
import logging
import os
from contextlib import asynccontextmanager
from typing import Set
from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.api.v1.api import api_router
from app.core.config import settings
from app.database.base import Base
from app.database.session import AsyncSessionLocal, async_engine
from app.models.department_ward import Department
from app.database.seed_data import seed_database


class ConnectionManager:
    """WebSocket Connection Manager for Live Dashboard Broadcasts."""
    def __init__(self):
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.discard(websocket)

    async def broadcast(self, message: dict):
        dead_connections = set()
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                dead_connections.add(connection)
        for dead in dead_connections:
            self.active_connections.discard(dead)


ws_manager = ConnectionManager()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup & shutdown events."""
    is_vercel_postgres = bool(os.getenv("VERCEL")) and "localhost" not in settings.DATABASE_URL
    if not is_vercel_postgres:
        # Ensure tables exist in local/container database
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            # Non-destructive column check for existing SQLite/Postgres DBs
            try:
                from sqlalchemy import text
                if conn.dialect.name == "sqlite":
                    cols = {row[1] for row in (await conn.execute(text("PRAGMA table_info(grievances)"))).fetchall()}
                    if "is_simulated" not in cols:
                        await conn.execute(text("ALTER TABLE grievances ADD COLUMN is_simulated BOOLEAN NOT NULL DEFAULT 0"))
                    if "simulation_run_id" not in cols:
                        await conn.execute(text("ALTER TABLE grievances ADD COLUMN simulation_run_id VARCHAR(64)"))
                else:
                    await conn.execute(text("ALTER TABLE grievances ADD COLUMN IF NOT EXISTS is_simulated BOOLEAN NOT NULL DEFAULT FALSE"))
                    await conn.execute(text("ALTER TABLE grievances ADD COLUMN IF NOT EXISTS simulation_run_id VARCHAR(64)"))
            except Exception as e:
                print(f"Notice: Column check skipped: {e}")

        # Automatically seed initial baseline municipal data if empty
        try:
            await seed_database()
        except Exception as e:
            print(f"Notice: Automatic DB seeding skipped or encountered error: {e}")

    # Pre-warm ML models at startup to avoid cold-start latency on first request
    try:
        from app.ml import classifier_instance, sla_predictor_instance
        classifier_instance.load_or_train()
        sla_predictor_instance.load_or_train()
    except Exception as e:
        print(f"Notice: ML pre-warm skipped: {e}")

    yield

    # Clean up connections on shutdown
    await async_engine.dispose()


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.VERSION,
    description=settings.DESCRIPTION,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# CORS Middleware
_cors_origins = list(settings.BACKEND_CORS_ORIGINS)
if settings.FRONTEND_URL:
    _frontend_origin = settings.FRONTEND_URL.strip().rstrip("/")
    if _frontend_origin and _frontend_origin not in _cors_origins:
        _cors_origins.append(_frontend_origin)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_origin_regex=settings.BACKEND_CORS_ORIGIN_REGEX,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    """Prevent internal stack traces or secrets from leaking in 500 responses."""
    logging.getLogger(__name__).exception("Unhandled server error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for Docker container probes and load balancers."""
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "version": settings.VERSION,
    }


@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    """Real-time WebSocket endpoint for live executive dashboard updates."""
    await ws_manager.connect(websocket)
    try:
        # Send initial confirmation message
        await websocket.send_text(
            json.dumps({"event": "CONNECTED", "message": "CivicPredict Live WebSocket Established"})
        )
        while True:
            # Keep-alive receive
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text(json.dumps({"event": "pong"}))
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception:
        ws_manager.disconnect(websocket)
