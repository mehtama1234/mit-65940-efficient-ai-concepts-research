"""End-to-end tests for Goal 1 (Governed Rollout + Auto-Rollback), Goal 2 (Unified Compose), and Goal 3 (GPU Serving Acceptance Runner)."""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
import yaml
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.config import BACKEND_ROOT, REPO_ROOT
from app.main import app
from app.services.router_fleet import governed_rollout_target, rollback_target

ROUTER_ROOT = BACKEND_ROOT.parent / "router"
if str(ROUTER_ROOT) not in sys.path:
    sys.path.insert(0, str(ROUTER_ROOT))
EXPERIMENTS_ROOT = BACKEND_ROOT.parent / "experiments"
if str(EXPERIMENTS_ROOT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENTS_ROOT))

from roofline_router.benchmark import MultiHostASGITransport  # noqa: E402
from roofline_router.proxy import RouterConfig, create_app  # noqa: E402
from gpu_serving_acceptance_runner import run_serving_acceptance  # noqa: E402


def _make_echo_worker() -> FastAPI:
    w = FastAPI()

    @w.post("/v1/chat/completions")
    async def completions(request: Request) -> dict:
        body = await request.json()
        prompt = body["messages"][-1]["content"]
        # Echo OK-0 / OK-1 / OK-2 so task cases pass deterministically
        return {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "model": body.get("model", "mock"),
            "choices": [{"index": 0, "message": {"role": "assistant", "content": f"Verified: {prompt}"}}],
        }

    return w


def test_governed_rollout_passes_and_auto_rolls_back_on_canary_breach():
    async def _run() -> None:
        w_url = "http://worker-1"
        admin_tok = "test-router-admin-secret-0123456789"
        backend_transport = MultiHostASGITransport({w_url: _make_echo_worker()})
        router_app = create_app(
            RouterConfig(backends=[w_url], low_threshold=18, high_threshold=24, prefix_chars=512),
            transport=backend_transport,
            admin_token=admin_tok,
        )
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=router_app), base_url="http://router") as client:
            # 1. Clean governed rollout 18/24 -> 21/28
            ok_res = await governed_rollout_target(
                client,
                "http://router",
                low=21,
                high=28,
                prefix_chars=1024,
                approval_ref="approval:atlas-receipt-001",
                rollback_ref="runbook:router-rollback-v1",
                kill_max_avg_latency_ms=500.0,
                admin_token=admin_tok,
            )
            assert ok_res["outcome"] == "canary_passed"
            assert ok_res["ok"] is True
            assert ok_res["claims_allowed"] is False
            assert ok_res["rollback_snapshot"] == {"low_threshold": 18, "high_threshold": 24, "prefix_chars": 512}
            assert admin_tok not in json.dumps(ok_res)
            st1 = (await client.get("/admin/status")).json()
            assert st1["thresholds"] == {"low": 21, "high": 28}
            assert st1["prefix_chars"] == 1024

            # Send 1 real request so Prometheus records positive latency sum/count
            r = await client.post(
                "/v1/chat/completions",
                json={"model": "mock", "messages": [{"role": "user", "content": "OK-0"}]},
            )
            assert r.status_code == 200

            # 2. Triggered automatic canary rollback: kill ceiling 0.0001ms forces breach -> reverts to 21/28
            rb_res = await governed_rollout_target(
                client,
                "http://router",
                low=10,
                high=14,
                prefix_chars=256,
                approval_ref="approval:atlas-receipt-002",
                rollback_ref="runbook:router-rollback-v1",
                kill_max_avg_latency_ms=0.0001,
                admin_token=admin_tok,
            )
            assert rb_res["outcome"] == "auto_rolled_back"
            assert rb_res["ok"] is False
            assert rb_res["canary"]["healthy"] is False
            assert "exceeded kill ceiling" in rb_res["canary"]["breach_reason"]
            st2 = (await client.get("/admin/status")).json()
            assert st2["thresholds"] == {"low": 21, "high": 28}
            assert st2["prefix_chars"] == 1024

            # 3. Manual rollback back to 18/24
            man = await rollback_target(
                client,
                "http://router",
                low=18,
                high=24,
                prefix_chars=512,
                rollback_ref="runbook:router-rollback-v1",
                admin_token=admin_tok,
            )
            assert man["outcome"] == "manual_rolled_back"
            assert (await client.get("/admin/status")).json()["thresholds"] == {"low": 18, "high": 24}

        await backend_transport.aclose()

    asyncio.run(_run())


def test_governed_rollout_api_fails_closed_without_auth():
    with TestClient(app) as client:
        r = client.post(
            "/api/v1/serving/fleet/governed-rollout",
            json={
                "targets": ["http://127.0.0.1:8080"],
                "b_on": 18,
                "b_off": 24,
                "approval_ref": "approval:test-001",
                "rollback_ref": "runbook:rollback-v1",
            },
        )
        assert r.status_code in {401, 503}


def test_unified_dual_repo_compose_yaml_valid():
    compose_path = REPO_ROOT / "platform/deploy/docker-compose.unified.yml"
    data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    services = set(data["services"].keys())
    assert {"gateway", "rooflineos-studio", "roofline-router", "atlas-postgres", "atlas-redis", "atlas-backend", "prometheus", "grafana"} <= services
    assert data["services"]["gateway"]["ports"] == ["127.0.0.1:8090:8090"]


def test_gpu_serving_acceptance_runner_rehearsal_and_fail_closed(tmp_path: Path):
    async def _run() -> None:
        w_url = "http://worker-1"
        admin_tok = "test-gpu-runner-admin-secret"
        backend_transport = MultiHostASGITransport({w_url: _make_echo_worker()})
        router_app = create_app(
            RouterConfig(backends=[w_url], low_threshold=18, high_threshold=24, prefix_chars=512),
            transport=backend_transport,
            admin_token=admin_tok,
        )
        router_transport = httpx.ASGITransport(app=router_app)

        # 1. Without --dry-run-local-rehearsal, fails closed because production preflight is blocked
        try:
            await run_serving_acceptance(
                router_url="http://router",
                model_id="mock-72b",
                out_dir=tmp_path / "blocked",
                dry_run_local_rehearsal=False,
                admin_token=admin_tok,
                transport=router_transport,
            )
            raise AssertionError("Expected fail-closed preflight error")
        except RuntimeError as exc:
            assert "Production preflight blocked" in str(exc)

        # 2. With dry_run_local_rehearsal=True, executes Arm A vs Arm B and writes SHA-256 bundle
        out_dir = tmp_path / "rehearsal"
        receipt = await run_serving_acceptance(
            router_url="http://router",
            model_id="mock-72b",
            out_dir=out_dir,
            b_on=18,
            b_off=24,
            concurrency=4,
            dry_run_local_rehearsal=True,
            admin_token=admin_tok,
            transport=router_transport,
        )
        assert receipt["telemetry_mode"] == "local_rehearsal_proxy"
        assert receipt["claims_allowed"] is False
        assert receipt["decision"] == "hold"
        assert receipt["arm_a_static"]["speculation_off"] == 12
        assert receipt["arm_b_adaptive"]["speculation_on"] == 12
        assert receipt["arm_b_adaptive"]["task_score"] == 1.0
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
        assert set(manifest["bundle_files"]) == {
            "preflight-receipt.json",
            "arm-a-static.json",
            "arm-b-adaptive.json",
            "comparison-receipt.json",
        }
        await backend_transport.aclose()

    asyncio.run(_run())


def test_drift_feedback_proposal_and_5_family_acceptance_runner(tmp_path: Path, capsys):
    from app.cli import main as cli_main

    # 1. Goal A: Create a logged preflight/compiler run and emit a Drift Feedback Proposal
    with TestClient(app) as client:
        pf = client.post("/api/v1/preflight/evaluate", json={"family": "serving"})
        assert pf.status_code == 200
        run_id = pf.json()["run_id"]

        prop = client.post(
            "/api/v1/ledger/propose-drift-feedback",
            json={
                "run_id": run_id,
                "reason": "Canary average latency exceeded 250 ms ceiling during burst traffic; auto-rolled back.",
                "disproof_signal": "triggers_disproof",
                "target_atlas_slug": "speculative-decoding-and-disaggregated-serving",
            },
        )
        assert prop.status_code == 200
        pdata = prop.json()
        assert pdata["status"] == "draft_awaiting_meaning_review"
        assert pdata["claims_allowed"] is False
        assert pdata["atlas_promotion_authorized"] is False
        assert pdata["source_run_id"] == run_id
        assert len(pdata["proposal_sha256"]) == 64

    # 2. Goal C: Symmetric 5-family acceptance runner via roofline-cli accept
    for fam in ("serving", "precision", "edge", "visual", "training"):
        # Fail-closed without --dry-run-local-rehearsal
        blocked_code = cli_main(["accept", "--family", fam, "--out-dir", str(tmp_path / f"blocked-{fam}")])
        assert blocked_code == 2
        capsys.readouterr()

        # Rehearsal mode succeeds and produces all 5 SHA-256-hashed files with decision=hold
        out_dir = tmp_path / f"rehearsal-{fam}"
        ok_code = cli_main(["accept", "--family", fam, "--out-dir", str(out_dir), "--dry-run-local-rehearsal", "--json"])
        assert ok_code == 0
        rec = json.loads(capsys.readouterr().out)
        assert rec["family"] == fam
        assert rec["decision"] == "hold"
        assert rec["claims_allowed"] is False
        manifest = json.loads((out_dir / "manifest.json").read_text(encoding="utf-8"))
        assert set(manifest["bundle_files"]) == {
            "preflight-receipt.json",
            "arm-a-baseline.json",
            "arm-b-candidate.json",
            "comparison-receipt.json",
        }

