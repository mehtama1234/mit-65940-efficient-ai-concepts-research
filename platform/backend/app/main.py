"""RooflineOS FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import BACKEND_ROOT
from app.db import db_health_check, init_db
from app.middleware import (
    RequestObservabilityAndSecurityMiddleware,
    SlidingWindowRateLimitMiddleware,
    parse_cors_origins,
)
from app.routers import cluster, edge, knowledge, ledger, metrics, mission, preflight, quant, serving, visual


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RooflineOS API",
    version="0.4.0",
    description="Physics-grounded Efficient AI Control Plane & Compiler Backend",
    lifespan=lifespan,
)

app.add_middleware(RequestObservabilityAndSecurityMiddleware)
app.add_middleware(SlidingWindowRateLimitMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=parse_cors_origins(),
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/v1/ready", tags=["health"])
def readiness_probe():
    """Readiness probe verifying SQLite WAL persistence and core append-only tables."""
    try:
        db_status = db_health_check()
        return {"status": "ready", **db_status}
    except Exception as exc:
        return JSONResponse(status_code=503, content={"status": "not_ready", "error": str(exc)})


app.include_router(knowledge.router)
app.include_router(metrics.router)
app.include_router(ledger.router)
app.include_router(mission.router)
app.include_router(preflight.router)
app.include_router(serving.router)
app.include_router(quant.router)
app.include_router(edge.router)
app.include_router(cluster.router)
app.include_router(visual.router)

# Single-container production mode: serve built React Studio if dist/ exists
_FRONTEND_DIST = BACKEND_ROOT.parent / "frontend" / "dist"
if (_FRONTEND_DIST / "index.html").is_file():
    from fastapi.staticfiles import StaticFiles

    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="studio_spa")
