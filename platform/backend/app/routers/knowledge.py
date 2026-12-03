"""Knowledge Graph & Runs history router (/api/v1/knowledge/*, /api/v1/runs)."""
from __future__ import annotations

from fastapi import APIRouter

from app.config import HARDWARE_CATALOG
from app.db import recent_runs
from app.services.frontier_bridge import load_frontier_signals
from app.services.knowledge_service import load_knowledge_graph

router = APIRouter(prefix="/api/v1", tags=["knowledge"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "rooflineos-backend", "telemetry_mode": "simulated_physics_kernel"}


@router.get("/hardware")
def list_hardware() -> dict:
    return {"hardware": list(HARDWARE_CATALOG.values())}


@router.get("/knowledge/graph")
def knowledge_graph() -> dict:
    return load_knowledge_graph()


@router.get("/knowledge/frontier-signals")
def frontier_signals() -> dict:
    return load_frontier_signals()


@router.get("/runs")
def list_runs(limit: int = 20) -> dict:
    return {"runs": recent_runs(limit=limit)}
