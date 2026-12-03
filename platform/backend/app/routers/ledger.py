"""Experiment & Verification Audit Ledger router (/api/v1/ledger/*)."""
from __future__ import annotations

import csv
import io
import json
from typing import Any

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import Response

from app.db import get_run_by_id, ledger_stats, query_runs

router = APIRouter(prefix="/api/v1/ledger", tags=["ledger"])


def _flatten_dict(obj: dict[str, Any], prefix: str = "") -> dict[str, Any]:
    out: dict[str, Any] = {}
    for k, v in obj.items():
        key = f"{prefix}.{k}" if prefix else k
        if isinstance(v, dict):
            out.update(_flatten_dict(v, key))
        else:
            out[key] = v
    return out


@router.get("/runs")
def list_ledger_runs(
    limit: int = Query(default=25, ge=1, le=200),
    module: str | None = None,
    hardware_id: str | None = None,
    passed_only: bool = False,
) -> dict[str, Any]:
    runs = query_runs(limit=limit, module=module, hardware_id=hardware_id, passed_only=passed_only)
    return {
        "telemetry_mode": "sqlite_audit_ledger",
        "claims_allowed": False,
        "stats": ledger_stats(),
        "runs": runs,
    }


@router.get("/diff")
def diff_ledger_runs(run_a: int, run_b: int) -> dict[str, Any]:
    a = get_run_by_id(run_a)
    b = get_run_by_id(run_b)
    if a is None or b is None:
        raise HTTPException(status_code=404, detail=f"Run not found (run_a={run_a}, run_b={run_b})")

    flat_a = _flatten_dict(a["summary"])
    flat_b = _flatten_dict(b["summary"])
    all_keys = sorted(set(flat_a) | set(flat_b))
    deltas: list[dict[str, Any]] = []
    for k in all_keys:
        va = flat_a.get(k)
        vb = flat_b.get(k)
        if va == vb:
            continue
        delta: float | None = None
        if isinstance(va, (int, float)) and isinstance(vb, (int, float)) and not isinstance(va, bool) and not isinstance(vb, bool):
            delta = round(float(vb) - float(va), 4)
        deltas.append({"metric": k, "run_a_val": va, "run_b_val": vb, "delta": delta})

    return {
        "telemetry_mode": "sqlite_audit_ledger",
        "claims_allowed": False,
        "run_a": {"id": a["id"], "module": a["module"], "hardware_id": a["hardware_id"], "passed": a["passed_kill_criteria"], "created_at": a["created_at"]},
        "run_b": {"id": b["id"], "module": b["module"], "hardware_id": b["hardware_id"], "passed": b["passed_kill_criteria"], "created_at": b["created_at"]},
        "changed_count": len(deltas),
        "deltas": deltas,
    }


@router.get("/export.csv")
def export_ledger_csv(
    limit: int = Query(default=100, ge=1, le=200),
    module: str | None = None,
) -> Response:
    runs = query_runs(limit=limit, module=module)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["id", "created_at", "module", "hardware_id", "passed_kill_criteria", "summary_json"])
    for r in runs:
        writer.writerow([
            r["id"],
            r["created_at"],
            r["module"],
            r["hardware_id"],
            r["passed_kill_criteria"],
            json.dumps(r["summary"], sort_keys=True),
        ])
    return Response(
        content=buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="rooflineos-audit-ledger.csv"'},
    )
