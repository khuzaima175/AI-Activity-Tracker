"""FastAPI Web Application Factory for The Silent AI Daily Auditor."""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from core.config import AppConfig, load_config
from web.routers import audit, status, stream, timeline, sessions, preferences
from web.security import install_security
from web.services.broadcast_hub import get_broadcast_hub

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(app: FastAPI):
    loop = asyncio.get_running_loop()
    hub = get_broadcast_hub()
    hub.loop = loop
    yield


def create_app(config: AppConfig = None) -> FastAPI:
    """Create and configure the FastAPI application."""
    if config is None:
        config = load_config()

    app = FastAPI(
        title="The Silent AI Daily Auditor",
        description="Local-first executive productivity dashboard and real-time life chronicle.",
        version="2.0.0",
        lifespan=lifespan,
    )

    # CORS Middleware
    origins = getattr(config.web, "cors_origins", ["http://127.0.0.1:8420", "http://localhost:8420"])
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Include API Routers
    app.include_router(status.router)
    app.include_router(timeline.router)
    app.include_router(stream.router)
    app.include_router(audit.router)
    app.include_router(sessions.router)
    app.include_router(preferences.router)
    install_security(app, config)

    # Mount Static Assets & HTML Root
    if STATIC_DIR.exists():
        app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

        @app.get("/", include_in_schema=False)
        async def serve_index():
            index_file = STATIC_DIR / "index.html"
            if index_file.exists():
                return FileResponse(index_file)
            return {"message": "Silent AI Daily Auditor API running. Static frontend not yet compiled."}

    return app


_default_app: FastAPI | None = None


def __getattr__(name: str):
    global _default_app
    if name == "app":
        if _default_app is None:
            _default_app = create_app()
        return _default_app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
