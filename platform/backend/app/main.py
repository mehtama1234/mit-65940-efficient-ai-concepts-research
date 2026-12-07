"""RooflineOS FastAPI application entrypoint."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import BACKEND_ROOT
from app.db import init_db
from app.routers import cluster, edge, knowledge, ledger, metrics, mission, preflight, quant, serving, visual


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="RooflineOS API",
    version="0.3.0",
    description="Physics-grounded Efficient AI Control Plane & Compiler Backend",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
