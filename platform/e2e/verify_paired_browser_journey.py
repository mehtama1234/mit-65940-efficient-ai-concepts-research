#!/usr/bin/env python3
"""Live paired cross-repo browser journey:
Atlas live EvidenceBundle -> RooflineOS Mission Control (Chromium Playwright + signed compile cookie + CSRF)
-> Atlas AgentOS verifier run & replay -> held DecisionReceipt -> Atlas Curator Feedback Proposal.

Honesty boundary: this proves live cross-repo UI-to-API-to-AgentOS-to-Atlas integration with
a real source-pinned Atlas EvidenceBundle and local ephemeral RS256 keys. It does NOT establish
external IdP/JWKS identity, named hardware target acceptance, or independent human review.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

E2E_DIR = Path(__file__).resolve().parent
if str(E2E_DIR) not in sys.path:
    sys.path.insert(0, str(E2E_DIR))

from verify_cross_repo_plan_review import (  # noqa: E402
    ATLAS_BACKEND,
    ATLAS_ROOT,
    PAIR_ROOT,
    REPO_ROOT,
    ROOFLINE_BACKEND,
    free_port,
    http_json,
    signed_identity_fixture,
    start_service,
    wait_healthy,
)


def git_revision(repo: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=repo, text=True).strip()


def wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status < 500:
                    return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"Timed out waiting for {url}")


def main() -> int:
    atlas_port = free_port()
    roofline_port = free_port()
    frontend_port = free_port()
    identity = signed_identity_fixture()
    csrf_secret = secrets.token_urlsafe(32)
    frontend_origin = f"http://127.0.0.1:{frontend_port}"

    with tempfile.TemporaryDirectory(prefix="paired-browser-journey-") as tmp_str:
        tmp = Path(tmp_str)
        atlas_log = (tmp / "atlas.log").open("wb+")
        roofline_log = (tmp / "roofline.log").open("wb+")
        front_log = (tmp / "frontend.log").open("wb+")

        atlas_proc = start_service(
            ATLAS_BACKEND,
            atlas_port,
            sys.executable,
            {
                "DATABASE_URL": f"sqlite:///{tmp / 'atlas.db'}",
                "REPOS_ROOT": str(PAIR_ROOT),
                "PLATFORM_ENVIRONMENT": "test",
                "PLATFORM_AUTH_ISSUER": identity["issuer"],
                "PLATFORM_AUTH_AUDIENCE": identity["agent_audience"],
                "PLATFORM_AUTH_PUBLIC_KEY_PEM": identity["public_key"],
                "PLATFORM_AUTH_SERVICE_POLICIES_JSON": json.dumps(
                    {
                        "service:rooflineos-e2e": {
                            "roles": ["agent_service"],
                            "scopes": ["agent:run", "agent:read", "atlas:evidence:read", "atlas:feedback:propose", "atlas:feedback:read"],
                        },
                        "service:other-tenant": {
                            "roles": ["agent_service"],
                            "scopes": ["agent:run", "agent:read", "atlas:feedback:read"],
                        },
                    },
                    separators=(",", ":"),
                ),
                "ATLAS_ACCESS_POLICY_JSON": identity["atlas_access_policy_json"],
                "PLATFORM_AUTH_CSRF_SECRET": csrf_secret,
            },
            atlas_log,
        )
        roofline_proc = start_service(
            ROOFLINE_BACKEND,
            roofline_port,
            sys.executable,
            {
                "ROOFLINE_DB_PATH": str(tmp / "roofline.db"),
                "FRONTIER_SIGNAL_ATLAS_ROOT": str(ATLAS_ROOT),
                "PLATFORM_ENVIRONMENT": "local",
                "PLATFORM_AUTH_LOCAL_FIXTURE": "true",
                "PLATFORM_AUTH_ISSUER": identity["issuer"],
                "PLATFORM_AUTH_AUDIENCE": identity["roofline_audience"],
                "PLATFORM_AUTH_PUBLIC_KEY_PEM": identity["public_key"],
                "ROOFLINEOS_SESSION_ORIGIN": frontend_origin,
                "ROOFLINEOS_COMPILE_CSRF_SECRET": os.urandom(48).hex(),
            },
            roofline_log,
        )
        front_env = dict(os.environ)
        front_env["ROOFLINEOS_E2E_API_PORT"] = str(roofline_port)
        front_proc = subprocess.Popen(
            ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", str(frontend_port), "--strictPort"],
            cwd=REPO_ROOT / "platform/frontend",
            env=front_env,
            stdout=front_log,
            stderr=subprocess.STDOUT,
        )

        try:
            wait_healthy(atlas_proc, atlas_log, f"http://127.0.0.1:{atlas_port}/api/v1/health")
            wait_healthy(roofline_proc, roofline_log, f"http://127.0.0.1:{roofline_port}/api/v1/health")
            wait_http(f"{frontend_origin}/")

            # 1. Fetch a REAL source-pinned EvidenceBundle from live Atlas API
            status, themes = http_json(f"http://127.0.0.1:{atlas_port}/api/v1/atlas/themes")
            assert status == 200 and themes, f"Atlas themes failed: {status}"
            evidence = None
            for theme in themes:
                st, cand = http_json(
                    f"http://127.0.0.1:{atlas_port}/api/v1/atlas/contracts/evidence-bundles/{theme['id']}",
                    headers={"Authorization": f"Bearer {identity['agent_run_token']}"},
                )
                if st == 200 and cand.get("sources", [{}])[0].get("source_ref", "").startswith(f"{ATLAS_ROOT.name}/mml/"):
                    evidence = cand
                    break
            assert evidence is not None, "No live Atlas MML EvidenceBundle found"
            src = evidence["sources"][0]

            # 2. Construct source-bound MissionSpec tied to that live Atlas EvidenceBundle
            task_suite = {
                "suite_id": "eval-suite:paired-browser-v1",
                "version": "1.0.0",
                "cases": [
                    {"case_id": f"case-{i}", "prompt": f"case-{i}", "expected_substrings": ["ok"]}
                    for i in range(10)
                ],
            }
            suite_sha = hashlib.sha256(
                json.dumps(task_suite, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            ).hexdigest()
            mission = {
                "contract_type": "MissionSpec",
                "contract_version": "1.0.0",
                "id": "mission:paired-browser-journey",
                "created_at": "2026-12-07T00:00:00Z",
                "producer": {
                    "system": "signal_desk",
                    "version": "paired-browser-journey-1",
                    "repository": "https://github.com/mehtama1234/frontier-signal-atlas",
                    "revision": git_revision(ATLAS_ROOT),
                },
                "title": "Live Paired Browser Journey (Atlas -> RooflineOS -> AgentOS)",
                "outcome": "Compile a live Atlas EvidenceBundle in RooflineOS Mission Control via browser session and verify in AgentOS.",
                "decision_owner": "paired-browser-journey-runner",
                "workload": {
                    "family": "serving",
                    "profile": {
                        "profile_version": "rooflineos.serving.v1",
                        "modality": "llm",
                        "hardware_id": "h100_sxm_80gb",
                        "model_params_b": 70,
                        "num_devices": 8,
                        "target_bits": 4,
                        "context_tokens": 32768,
                        "task_evaluation_sha256": suite_sha,
                        "task_evaluation_case_count": len(task_suite["cases"]),
                    },
                    "task_evaluation_ref": task_suite["suite_id"],
                },
                "constraints": [
                    {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio"},
                    {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms"},
                    {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms"},
                ],
                "evidence_bundle_refs": [evidence["id"]],
                "risk_class": "analysis",
            }
            contract_input = {"mission_spec": mission, "evidence_bundles": [evidence]}

            # 3. Real Chromium Playwright interaction on RooflineOS Mission Control
            console_errors: list[str] = []
            failed_reqs: list[str] = []
            with sync_playwright() as p:
                browser = p.chromium.launch()
                ctx = browser.new_context(viewport={"width": 1280, "height": 800})
                ctx.add_cookies([
                    {
                        "name": "rooflineos_read_session",
                        "value": "browser-session-fixture",
                        "domain": "127.0.0.1",
                        "path": "/api/v1/mission/contracts",
                        "httpOnly": True,
                        "sameSite": "Strict",
                    },
                    {
                        "name": "rooflineos_compile_session",
                        "value": identity["operator_token"],
                        "domain": "127.0.0.1",
                        "path": "/api/v1/mission",
                        "httpOnly": True,
                        "sameSite": "Strict",
                    },
                ])
                page = ctx.new_page()
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("requestfailed", lambda r: failed_reqs.append(f"{r.method} {r.url} ({r.failure})"))

                page.goto(f"{frontend_origin}/", wait_until="networkidle")
                page.wait_for_selector('[data-testid="source-bound-compile-input"]')
                page.locator('[data-testid="source-bound-compile-input"]').fill(json.dumps(contract_input))
                page.click('[data-testid="source-bound-compile-button"]')
                page.wait_for_selector('[data-testid="source-bound-compile-output"]', timeout=15000)
                handoff = json.loads(page.locator('[data-testid="source-bound-compile-output"]').input_value())
                ctx.close()
                browser.close()

            assert not console_errors, f"Browser console errors: {console_errors}"
            assert not failed_reqs, f"Browser failed requests: {failed_reqs}"
            assert handoff["mission_spec"] == mission
            assert handoff["evidence_bundles"] == [evidence]
            plan = handoff["plan_bundle"]
            assert plan["contract_type"] == "PlanBundle"
            assert plan["selected_candidate_id"] is None
            assert plan["approval_required"] is True
            assert plan["extensions"]["rooflineos"]["claims_allowed"] is False

            # 4. Submit exact browser-compiled handoff to live Atlas AgentOS verifiers
            agent_headers = {"Authorization": f"Bearer {identity['atlas_agent_run_token']}"}
            st, launch = http_json(
                f"http://127.0.0.1:{atlas_port}/api/v1/departments/runs",
                {
                    "blueprint_id": "roofline-plan-review",
                    "input_contract": handoff,
                    "max_verifier_steps": 7,
                },
                headers=agent_headers,
            )
            assert st == 201, f"AgentOS launch failed: HTTP {st} {launch}"
            run_url = f"http://127.0.0.1:{atlas_port}/api/v1/departments/runs/{launch['id']}"
            deadline = time.monotonic() + 15
            st, run = http_json(run_url, headers=agent_headers)
            while st == 200 and run.get("status") == "running" and time.monotonic() < deadline:
                time.sleep(0.1)
                st, run = http_json(run_url, headers=agent_headers)
            assert st == 200 and run["status"] == "completed", f"AgentOS run failed: HTTP {st} {run}"

            by_type = {c["contract_type"]: c["contract"] for c in run.get("platform_contracts", [])}
            receipt = by_type["DecisionReceipt"]
            assert receipt["decision"] == "hold"
            assert receipt["claims_allowed"] is False
            assert receipt["extensions"]["agentos"]["execution_authorized"] is False

            # 5. Persist held receipt to Atlas Feedback Curator Queue
            st, prop_resp = http_json(
                f"http://127.0.0.1:{atlas_port}/api/v1/platform/feedback/runs/{launch['id']}/proposals",
                method="POST",
                headers={"Authorization": f"Bearer {identity['agent_run_token']}"},
            )
            assert st == 201, f"Feedback proposal failed: HTTP {st} {prop_resp}"
            prop = prop_resp["proposal"]
            assert prop["status"] == "draft_awaiting_meaning_review"
            assert prop["claims_allowed"] is False
            assert prop["atlas_promotion_authorized"] is False
            assert any(
                s.get("source_ref") == src["source_ref"] and s.get("source_sha256") == src["sha256"]
                for s in prop["source"]["source_refs"]
            ), "Atlas proposal lost live EvidenceBundle SHA-256 lineage"

            print(f"PASS PAIRED BROWSER JOURNEY:")
            print(f"  RooflineOS rev: {git_revision(REPO_ROOT)} | Atlas rev: {git_revision(ATLAS_ROOT)}")
            print(f"  Live Atlas Evidence: {src['source_ref']} sha256={src['sha256'][:16]}...")
            print(f"  Browser-Compiled PlanBundle: {plan['id']} (candidates={len(plan['candidates'])}, selected=None, claims_allowed=False)")
            print(f"  Atlas AgentOS Run: {launch['id']} (status=completed, nodes={len(run['nodes'])}, receipt=hold)")
            print(f"  Atlas Curator Proposal: {prop_resp['id']} (status=draft_awaiting_meaning_review, claims_allowed=False)")
            return 0
        finally:
            for proc in (front_proc, roofline_proc, atlas_proc):
                proc.terminate()
            for proc in (front_proc, roofline_proc, atlas_proc):
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            for f in (front_log, roofline_log, atlas_log):
                f.close()


if __name__ == "__main__":
    raise SystemExit(main())
