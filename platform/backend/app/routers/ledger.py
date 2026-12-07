"""Experiment & Verification Audit Ledger router (/api/v1/ledger/*)."""
from __future__ import annotations

import csv
import hashlib
import io
import json
import os
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app.db import get_run_by_id, ledger_stats, log_simulation_run, query_runs
from app.services.calibration import MAX_SOURCE_BYTES, calibrate_source, validate_source_ref
from app.services.identity import Principal, require_principal

router = APIRouter(prefix="/api/v1/ledger", tags=["ledger"])


class CalibrationImportRequest(BaseModel):
    format: str = Field(pattern="^(jsonl|prometheus)$")
    hardware_id: str = Field(min_length=1, max_length=100)
    source_name: str = Field(min_length=1, max_length=160)
    source_ref: str = Field(min_length=1, max_length=512)
    source_text: str = Field(max_length=MAX_SOURCE_BYTES)


def _optional_ledger_reader(authorization: str | None) -> Principal | None:
    if authorization is None:
        if os.environ.get("PLATFORM_ENVIRONMENT", "production").casefold() == "local" and os.environ.get("PLATFORM_AUTH_LOCAL_FIXTURE") == "true":
            return require_principal(None, "ledger:read", required_role="operator")
        return None
    return require_principal(authorization, "ledger:read", required_role="operator")


@router.post("/calibrate")
def import_calibration(req: CalibrationImportRequest, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = require_principal(authorization, "telemetry:calibrate", required_role="operator")
    try:
        source_ref = validate_source_ref(req.source_ref)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    try:
        calibration = calibrate_source(text=req.source_text, source_format=req.format, hardware_id=req.hardware_id)
    except ValueError as exc:
        source_sha256 = hashlib.sha256(req.source_text.encode("utf-8")).hexdigest()
        run_id = log_simulation_run(
            module="telemetry_calibration_rejected", hardware_id=req.hardware_id,
            request_obj={"format": req.format, "source_name": req.source_name,
                         "source_ref": source_ref, "source_sha256": source_sha256},
            summary_obj={"telemetry_mode": "operator_supplied_telemetry", "claims_allowed": False,
                         "rejected": True, "reason": str(exc), "source_sha256": source_sha256},
            passed_kill=False,
            owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
        )
        raise HTTPException(status_code=422, detail={"message": str(exc), "run_id": run_id,
                                                     "source_sha256": source_sha256}) from exc
    calibration.update({"source_format": req.format, "source_name": req.source_name, "source_ref": source_ref})
    run_id = log_simulation_run(
        module="telemetry_calibration", hardware_id=req.hardware_id,
        request_obj={"format": req.format, "source_name": req.source_name,
                     "source_ref": source_ref, "source_sha256": calibration["source_sha256"]},
        summary_obj=calibration,
        passed_kill=calibration["acceptance_passed"],
        owner_tenant_id=principal.tenant_id, created_by_subject=principal.subject,
    )
    return {**calibration, "run_id": run_id}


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
    authorization: str | None = Header(default=None),
) -> dict[str, Any]:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    runs = query_runs(limit=limit, module=module, hardware_id=hardware_id, passed_only=passed_only, owner_tenant_id=tenant_id)
    return {
        "telemetry_mode": "sqlite_audit_ledger",
        "claims_allowed": False,
        "stats": ledger_stats(owner_tenant_id=tenant_id),
        "runs": runs,
    }


@router.get("/diff")
def diff_ledger_runs(run_a: int, run_b: int, authorization: str | None = Header(default=None)) -> dict[str, Any]:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    a = get_run_by_id(run_a, owner_tenant_id=tenant_id)
    b = get_run_by_id(run_b, owner_tenant_id=tenant_id)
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
    authorization: str | None = Header(default=None),
) -> Response:
    principal = _optional_ledger_reader(authorization)
    tenant_id = principal.tenant_id if principal else None
    runs = query_runs(limit=limit, module=module, owner_tenant_id=tenant_id)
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
