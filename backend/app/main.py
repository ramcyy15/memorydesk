"""MemoryDesk API entrypoint (FastAPI)."""

from __future__ import annotations

import logging
import threading
import time
from collections import defaultdict, deque
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .exceptions import ConflictStateError, NotFoundError, UpstreamError
from .routes import admin, chat, health, memories, sessions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger("memorydesk")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    missing = settings.missing_required()
    if missing:
        raise RuntimeError(
            "Missing required environment variables: " + ", ".join(missing)
        )
    logger.info(
        "MemoryDesk API starting (chat=%s, extract=%s, embed=%s)",
        settings.chat_model,
        settings.extract_model,
        settings.embed_model,
    )
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="MemoryDesk API",
        description="AI help desk with long-term customer memory.",
        version="1.0.0",
        lifespan=lifespan,
    )

    # CORS: explicit origins from env, optional regex for Vercel preview URLs.
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=list(settings.cors_origins),
            allow_origin_regex=settings.cors_origin_regex or None,
            allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
            allow_headers=["Content-Type", "X-Admin-Key"],
            allow_credentials=False,
        )

    # Simple in-memory per-IP rate limit to protect free-tier API keys.
    buckets: dict[str, deque[float]] = defaultdict(deque)
    lock = threading.Lock()
    limit = max(settings.rate_limit_per_minute, 1)

    @app.middleware("http")
    async def rate_limit_middleware(request: Request, call_next):
        path = request.url.path
        if (
            request.method != "OPTIONS"
            and path.startswith("/api/")
            and not path.startswith("/api/health")
            and not path.startswith("/api/admin/")
        ):
            forwarded = request.headers.get("x-forwarded-for", "")
            ip = forwarded.split(",")[0].strip() if forwarded else ""
            if not ip:
                ip = request.client.host if request.client else "unknown"
            now = time.monotonic()
            with lock:
                bucket = buckets[ip]
                while bucket and now - bucket[0] > 60:
                    bucket.popleft()
                if len(bucket) >= limit:
                    retry_after = max(1, int(60 - (now - bucket[0])))
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Too many requests. Please wait a moment."},
                        headers={"Retry-After": str(retry_after)},
                    )
                bucket.append(now)
        return await call_next(request)

    @app.exception_handler(NotFoundError)
    async def not_found_handler(_request: Request, exc: NotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(ConflictStateError)
    async def conflict_state_handler(_request: Request, exc: ConflictStateError):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(UpstreamError)
    async def upstream_handler(_request: Request, exc: UpstreamError):
        return JSONResponse(status_code=502, content={"detail": str(exc)})

    @app.exception_handler(Exception)
    async def unexpected_handler(_request: Request, exc: Exception):
        logger.exception("Unhandled error: %s", exc)
        return JSONResponse(
            status_code=500, content={"detail": "Internal server error."}
        )

    app.include_router(health.router)
    app.include_router(sessions.router)
    app.include_router(chat.router)
    app.include_router(memories.router)
    app.include_router(admin.router)

    @app.get("/", include_in_schema=False)
    def root():
        return {
            "name": "MemoryDesk API",
            "version": "1.0.0",
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()
