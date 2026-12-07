#!/usr/bin/env python3
"""Playwright E2E verification for RooflineOS across all 7 workspaces, desktop+mobile, light+dark."""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
import os
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import jwt
from playwright.sync_api import sync_playwright
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa

PLATFORM = Path(__file__).resolve().parents[1]
BACKEND = PLATFORM / "backend"
FRONTEND = PLATFORM / "frontend"


def wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status < 500:
                    return
        except Exception:
            time.sleep(0.3)
    raise RuntimeError(f"Timed out waiting for {url}")


def compile_contract_fixture() -> dict:
    atlas_root = Path(os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT", PLATFORM.parent.parent / "frontier-signal-atlas"))
    atlas = atlas_root / "contracts" / "platform" / "v1" / "examples"
    mission = json.loads((atlas / "mission-spec.json").read_text())
    evidence = json.loads((atlas / "evidence-bundle.json").read_text())
    mission["workload"] = {
        "family": "serving",
        "profile": {
            "profile_version": "rooflineos.serving.v1", "modality": "llm",
            "hardware_id": "h100_sxm_80gb", "model_params_b": 70, "num_devices": 8,
            "target_bits": 4, "context_tokens": 32768,
            "task_evaluation_sha256": "a" * 64, "task_evaluation_case_count": 10,
        },
        "task_evaluation_ref": "eval-suite:browser-contract-v1",
    }
    mission["constraints"] = [
        {"name": "task_quality", "operator": "gte", "value": 0.8, "unit": "ratio", "hard_limit": True},
        {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms", "hard_limit": True},
        {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms", "hard_limit": True},
    ]
    mission["title"] = "Synthetic browser compile contract"
    mission["outcome"] = "Exercise the browser handoff only; no AI workload is executed."
    return {"mission_spec": mission, "evidence_bundles": [evidence]}


def e2e_identity() -> dict[str, str]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = private_key.private_bytes(
        serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption(),
    ).decode()
    public_pem = private_key.public_key().public_bytes(
        serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()
    issuer, audience = "https://rooflineos-e2e.invalid", "rooflineos-e2e"
    token = jwt.encode({
        "iss": issuer, "aud": audience, "sub": "user:browser-e2e",
        "tenant_id": "tenant:browser-e2e", "roles": ["operator"],
        "scopes": ["mission:compile"],
        "iat": datetime.now(timezone.utc), "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
    }, private_pem, algorithm="RS256")
    return {"issuer": issuer, "audience": audience, "public_key": public_pem, "token": token}


def main() -> int:
    api_port = int(os.environ.get("ROOFLINEOS_E2E_API_PORT", "8000"))
    frontend_port = int(os.environ.get("ROOFLINEOS_E2E_FRONTEND_PORT", "4173"))
    frontend_origin = f"http://127.0.0.1:{frontend_port}"
    identity = e2e_identity()
    db_path = PLATFORM / "backend" / "rooflineos-e2e.db"
    back = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
        cwd=BACKEND,
        env={
            **os.environ,
            "PLATFORM_ENVIRONMENT": "local",
            "PLATFORM_AUTH_LOCAL_FIXTURE": "true",
            "PLATFORM_AUTH_ISSUER": identity["issuer"],
            "PLATFORM_AUTH_AUDIENCE": identity["audience"],
            "PLATFORM_AUTH_PUBLIC_KEY_PEM": identity["public_key"],
            "ROOFLINE_DB_PATH": str(db_path),
            "ROOFLINEOS_SESSION_ORIGIN": frontend_origin,
            "ROOFLINEOS_COMPILE_CSRF_SECRET": os.urandom(48).hex(),
        },
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    front = subprocess.Popen(
        [str(FRONTEND / "node_modules" / ".bin" / "vite"), "preview", "--host", "127.0.0.1", "--port", str(frontend_port)],
        cwd=FRONTEND,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_http(f"http://127.0.0.1:{api_port}/api/v1/health")
        wait_http(frontend_origin + "/")

        with sync_playwright() as p:
            browser = p.chromium.launch()
            for label, vp in [("desktop", {"width": 1280, "height": 800}), ("mobile", {"width": 390, "height": 844})]:
                ctx = browser.new_context(viewport=vp)
                if label == "desktop":
                    ctx.grant_permissions(["clipboard-read", "clipboard-write"], origin=frontend_origin)
                    ctx.add_cookies([{
                        "name": "rooflineos_read_session", "value": "browser-session-fixture",
                        "domain": "127.0.0.1", "path": "/api/v1/mission/contracts",
                        "httpOnly": True, "secure": False, "sameSite": "Strict",
                    }, {
                        "name": "rooflineos_compile_session", "value": identity["token"],
                        "domain": "127.0.0.1", "path": "/api/v1/mission",
                        "httpOnly": True, "secure": False, "sameSite": "Strict",
                    }])
                page = ctx.new_page()
                console_errors: list[str] = []
                failed_reqs: list[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on(
                    "requestfailed",
                    lambda r: failed_reqs.append(f"{r.method} {r.url} ({r.failure})")
                    if not ("/api/v1/serving/stream" in r.url and r.failure == "net::ERR_ABORTED")
                    else None,
                )

                page.goto(frontend_origin + "/", wait_until="networkidle")
                for theme in ("dark", "light"):
                    if theme == "light":
                        page.click(".theme-btn")
                    for tab in ("mission", "serving", "quant", "edge", "cluster", "visual", "knowledge"):
                        page.click(f'button[data-tab="{tab}"]')
                        page.wait_for_timeout(250)
                        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                        assert not overflow, f"Horizontal overflow on {label}/{theme}/{tab}"

                # Interactive checks on desktop
                if label == "desktop":
                    # Interactive check 1: TinyForge MCUNetV2 patch toggle flips peak SRAM >256 -> <=256
                    page.click('button[data-tab="edge"]')
                    try:
                        page.wait_for_selector("#edge-peak-sram")
                    except Exception:
                        print("DEBUG edge workspace did not render:", page.locator("body").inner_text()[:2000])
                        print("DEBUG browser console:", console_errors)
                        raise
                    before_txt = page.text_content("#edge-peak-sram") or ""
                    before_kb = float(before_txt.replace("KB", "").strip())
                    assert before_kb > 256.0, f"Expected full-frame overflow > 256 KB, got {before_kb}"
                    page.click("#toggle-mcunet-patch")
                    page.wait_for_timeout(350)
                    after_txt = page.text_content("#edge-peak-sram") or ""
                    after_kb = float(after_txt.replace("KB", "").strip())
                    assert after_kb <= 256.0, f"Expected MCUNetV2 patch <= 256 KB, got {after_kb}"

                    # Interactive check 2: ElasticServe SSE live replay receives ticks and finishes cleanly
                    page.click('button[data-tab="serving"]')
                    page.wait_for_timeout(250)
                    page.click("button.btn-primary")
                    page.wait_for_timeout(3400)
                    rows = page.locator("tbody tr").count()
                    assert rows >= 3, f"Expected SSE ticks in ElasticServe table, got {rows}"

                    # Interactive check 3: BitSmith Real Tensor Profiler measures kurtosis > 15
                    page.click('button[data-tab="quant"]')
                    page.wait_for_selector("#run-tensor-profiler")
                    page.click("#run-tensor-profiler")
                    page.wait_for_selector("#tensor-kurtosis")
                    kurt_val = float((page.text_content("#tensor-kurtosis") or "0").strip())
                    assert kurt_val > 15.0, f"Expected outlier activation kurtosis > 15, got {kurt_val}"

                    # Uploaded tensor interface is exercised with a bounded mock receipt.
                    page.route("**/api/v1/quant/profile-safetensors**", lambda route: route.fulfill(json={
                        "telemetry_mode": "uploaded_safetensors_tensors", "claims_allowed": False,
                        "source_sha256": "a" * 64, "source_verification": "uploaded_bytes_hash_pinned_origin_unverified",
                        "source_name": "fixture.safetensors", "run_id": 999,
                        "tensor_metadata": {"activations": {"name": "activations", "shape": [2, 3], "dtype": "F32", "element_count": 6},
                                             "weights": {"name": "weights", "shape": [3, 2], "dtype": "F32", "element_count": 6},
                                             "activation_samples": 2, "input_channels": 3, "output_channels": 2},
                        "statistics_method": "central_moments_kurtosis_and_max_over_median_abs_with_axis_zero_channels",
                        "calibration_candidates": {"smoothquant": {"formula": "fixture", "alpha": 0.5},
                                                   "awq": {"formula": "fixture", "salience_exponent": 0.5},
                                                   "svdquant": {"algorithm": "fixture", "rank": 1, "seed": 1,
                                                                "residual_energy_fraction": 0.1, "quant_max": 7,
                                                                "scale_formula": "fixture"}},
                        "channel_count": 3,
                        "channels": [{"channel": i, "activation": {"kurtosis": 1.0, "max_abs": 1.0,
                                       "median_abs": 0.5, "outlier_ratio_x": 2.0, "outlier_ratio_defined": True},
                                      "weight": {"kurtosis": 1.0, "max_abs": 1.0, "median_abs": 0.5,
                                                 "outlier_ratio_x": 2.0, "outlier_ratio_defined": True},
                                      "smoothquant_scale": 1.0, "awq_salience_scale": 1.0,
                                      "svdquant_residual_scale": 0.1} for i in range(3)],
                    }))
                    page.set_input_files('input[aria-label="Safetensors file"]', {
                        "name": "fixture.safetensors", "mimeType": "application/octet-stream", "buffer": b"fixture",
                    })
                    page.click('[data-testid="btn-profile-safetensors"]')
                    page.wait_for_selector('[data-testid="uploaded-tensor-receipt"]')
                    assert "origin_unverified" in (page.text_content('[data-testid="uploaded-tensor-receipt"]') or "")

                    # Interactive check 4: FastGen DC-AE 8x -> 32x token reduction + SVDQuant W4A4 toggle
                    page.click('button[data-tab="visual"]')
                    page.wait_for_selector("#fastgen-tokens")
                    page.select_option("#fastgen-dcae", "8")
                    page.wait_for_timeout(250)
                    tok_8x = int((page.text_content("#fastgen-tokens") or "0").replace(",", "").strip())
                    page.select_option("#fastgen-dcae", "32")
                    page.wait_for_timeout(250)
                    tok_32x = int((page.text_content("#fastgen-tokens") or "0").replace(",", "").strip())
                    assert tok_8x == tok_32x * 16, f"Expected 16x token cut for 32x vs 8x, got {tok_8x} vs {tok_32x}"

                    vram_on = float((page.text_content("#fastgen-vram") or "0").replace("GB", "").strip())
                    page.click("#toggle-svdquant-w4a4")
                    page.wait_for_timeout(250)
                    vram_off = float((page.text_content("#fastgen-vram") or "0").replace("GB", "").strip())
                    assert vram_off > vram_on, f"Expected FP16 VRAM ({vram_off}) > SVDQuant W4A4 ({vram_on})"

                    # Interactive check 5: Unified Mission Compiler loads presets, switches modalities, and renders artifacts
                    page.click('button[data-tab="mission"]')
                    page.wait_for_selector('[data-testid="mission-verdict-pill"]')
                    verdict_txt = (page.text_content('[data-testid="mission-verdict-pill"]') or "").strip()
                    assert verdict_txt == "SIMULATED FEASIBLE · DEPLOYMENT NOT AUTHORIZED", f"Expected explicit simulated feasibility label, got {verdict_txt}"
                    source_contract = compile_contract_fixture()
                    page.locator('[data-testid="source-bound-compile-input"]').fill(json.dumps(source_contract))
                    page.click('[data-testid="source-bound-compile-button"]')
                    page.wait_for_selector('[data-testid="source-bound-compile-output"]')
                    handoff = json.loads(page.locator('[data-testid="source-bound-compile-output"]').input_value())
                    assert handoff["mission_spec"] == source_contract["mission_spec"]
                    assert handoff["evidence_bundles"] == source_contract["evidence_bundles"]
                    assert handoff["plan_bundle"]["contract_type"] == "PlanBundle"
                    assert handoff["plan_bundle"]["selected_candidate_id"] is None
                    assert handoff["plan_bundle"]["approval_required"] is True
                    assert handoff["plan_bundle"]["extensions"]["rooflineos"]["claims_allowed"] is False
                    page.click('[data-testid="copy-source-bound-handoff"]')
                    page.wait_for_function("document.querySelector('[data-testid=copy-source-bound-handoff]')?.textContent === 'Copied'", timeout=3000)
                    page.click('[data-testid="preset-btn-local_4k_video_studio"]')
                    page.wait_for_timeout(300)
                    art_vis = page.text_content('[data-testid="mission-artifact-viewer"]') or ""
                    assert "fastgen-visual-runtime" in art_vis, f"Expected fastgen-visual-runtime artifact, got {art_vis[:80]}"
                    page.click('[data-testid="preset-btn-robotics_drone_mcu_256kb"]')
                    page.wait_for_timeout(300)
                    art_mcu = page.text_content('[data-testid="mission-artifact-viewer"]') or ""
                    assert "sram_cap_kb: 256" in art_mcu, f"Expected sram_cap_kb: 256 artifact, got {art_mcu[:80]}"
                    page.click('[data-testid="artifact-tab-adr_markdown"]')
                    page.wait_for_timeout(150)
                    art_adr = page.text_content('[data-testid="mission-artifact-viewer"]') or ""
                    assert "# RooflineOS Architecture Decision Record" in art_adr, "Expected ADR markdown header"

                    # Interactive check 6: Hardware Pareto Comparison + Live Proxy Verification Receipt
                    page.click('[data-testid="preset-btn-enterprise_coding_agent_70b"]')
                    page.wait_for_timeout(300)
                    page.click('[data-testid="btn-compare-hardware"]')
                    page.wait_for_selector('[data-testid="mission-compare-table"]')
                    cmp_rows = page.locator('[data-testid="mission-compare-table"] tbody tr').count()
                    assert cmp_rows >= 4, f"Expected >= 4 hardware comparison rows, got {cmp_rows}"
                    cmp_txt = page.text_content('[data-testid="mission-compare-table"]') or ""
                    assert "Simulated Accelerator Feasibility" in cmp_txt
                    assert "No deployment authorization" in cmp_txt

                    page.click('[data-testid="btn-verify-live"]')
                    page.wait_for_selector('[data-testid="mission-live-receipt"]', timeout=15000)

                    # Contract package download uses the same-origin signed-session cookie.
                    page.locator('[data-testid="review-bundle-plan-id"]').fill("plan:ui-test")
                    assert page.locator('[data-testid="export-review-bundle-button"]').is_enabled()
                    observed_bundle_request: dict[str, str] = {}

                    def review_bundle_fixture(route):
                        request = route.request
                        observed_bundle_request.update({
                            "method": request.method,
                            "url": request.url,
                            "cookie": request.headers.get("cookie", ""),
                        })
                        route.fulfill(status=200, body=b"review-bundle-fixture", headers={
                            "Content-Type": "application/zip",
                            "Content-Disposition": "attachment; filename=rooflineos-review-plan-ui-test.zip",
                            "X-Content-SHA256": "fixture-digest",
                        })

                    page.route("**/api/v1/mission/contracts/*/export-review-bundle", review_bundle_fixture)
                    with page.expect_download() as download_event:
                        page.click('[data-testid="export-review-bundle-button"]')
                    review_download = download_event.value
                    assert review_download.suggested_filename == "rooflineos-review-plan-ui-test.zip"
                    assert observed_bundle_request.get("method") == "GET"
                    assert "plan%3Aui-test" in observed_bundle_request.get("url", "")
                    assert "rooflineos_read_session=browser-session-fixture" in observed_bundle_request.get("cookie", "")
                    receipt_txt = page.text_content('[data-testid="mission-live-receipt"]') or ""
                    assert "VERIFIED_PASS" in receipt_txt, f"Expected VERIFIED_PASS in live receipt, got {receipt_txt}"
                    assert "deployment authorization is not granted" in receipt_txt, f"Expected deployment boundary in receipt, got {receipt_txt!r}"

                    # Interactive check 10: Calibration receipt and measured/theoretical roofline overlay
                    page.route("**/api/v1/ledger/calibrate", lambda route: route.fulfill(json={
                        "telemetry_mode": "operator_supplied_telemetry", "claims_allowed": False,
                        "run_id": 101, "hardware_id": "h100_sxm_80gb", "source_sha256": "a" * 64,
                        "source_format": "jsonl", "source_name": "playwright fixture", "source_ref": "e2e fixture",
                        "source_verification": "submitted_bytes_hash_pinned_origin_unverified",
                        "fit_method": "median_achieved_tflops_per_flops_byte_memory_bound_samples",
                        "sample_count": 3, "memory_bound_sample_count": 3, "drift_threshold_count": 0, "theoretical_peak_tflops": 989.0,
                        "measured": {"b_eff_tb_s": 3.0, "b_eff_mad_tb_s": 0.1, "i_ridge_flops_per_byte": 329.67,
                                     "kv_migration_latency_ms": {"available": False, "sample_count": 0, "median": None, "mad": None}},
                        "drift_flags": [], "acceptance_passed": True,
                    }))
                    page.get_by_label("Calibration source name").fill("playwright fixture")
                    page.get_by_label("Calibration source reference").fill("e2e fixture")
                    page.get_by_label("Raw calibration telemetry").fill("{\"sample_id\":\"x\",\"timestamp\":\"2026-11-30T00:00:00Z\"}")
                    page.click('[data-testid="btn-import-calibration"]')
                    page.wait_for_selector('[data-testid="calibration-receipt"]')
                    assert "operator_supplied_telemetry" in (page.text_content('[data-testid="calibration-receipt"]') or "")
                    chart_text = " ".join(page.locator("svg[aria-label='Roofline Curve'] text").all_text_contents())
                    assert "Measured ridge" in chart_text, f"Expected measured roofline overlay, got {chart_text}"

                    # Interactive check 9: Fleet inspection stays read-only until policy controls exist
                    page.route("**/api/v1/serving/fleet/status", lambda route: route.fulfill(json={
                        "telemetry_mode": "live_router_http", "claims_allowed": False, "ok": True,
                        "targets": [{"target": "http://router.test:8080", "ok": True,
                                     "status": {"policy": {"low": 18, "high": 24}},
                                     "metrics": "roofline_requests_total 3\\n"}],
                    }))
                    page.click('[data-testid="btn-send-policy-to-fleet"]')
                    page.wait_for_selector('[data-tab="serving"].active')
                    page.locator('textarea[aria-label="Router base URLs"]').fill("http://router.test:8080")
                    page.click("button:has-text('Poll Fleet Status + Metrics')")
                    page.wait_for_selector('[data-testid="router-fleet-status"]')
                    assert "roofline_requests_total" in (page.text_content('[data-testid="router-fleet-status"]') or "")
                    policy_button = page.locator('[data-testid="btn-apply-fleet-policy"]')
                    assert policy_button.is_disabled(), "Remote policy write must stay disabled until its approval and rollback controls are ready"
                    assert "authenticated approvals" in (page.text_content('[data-testid="router-fleet-panel"]') or "")

                    # Interactive check 7: SQLite Audit Ledger & Run Diffing
                    page.click('button[data-tab="mission"]')
                    page.wait_for_selector('[data-testid="audit-ledger-table"]')
                    ledger_rows = page.locator('[data-testid="audit-ledger-table"] tbody tr').count()
                    assert ledger_rows >= 2, f"Expected >= 2 audit ledger rows, got {ledger_rows}"
                    page.click('[data-testid="btn-diff-latest"]')
                    page.wait_for_selector('[data-testid="audit-ledger-diff"]')
                    diff_txt = page.text_content('[data-testid="audit-ledger-diff"]') or ""
                    assert "Run Diff:" in diff_txt, f"Expected Run Diff panel, got {diff_txt}"

                    # Interactive check 8: Frontier Signal Atlas -> Executable Mission Compiler bridge
                    page.click('button[data-tab="knowledge"]')
                    page.wait_for_selector('[data-testid="frontier-signal-bridge"]')
                    page.check('[data-testid="select-frontier-signal-test-time-search-coverage"]')
                    page.check('[data-testid="select-frontier-signal-mpc-learned-dynamics-safety"]')
                    page.click('[data-testid="btn-compile-cross-domain"]')
                    page.wait_for_selector('[data-testid="cross-domain-mission-result"]')
                    assert page.locator('[data-testid^="cross-domain-candidate-"]').count() >= 2
                    page.click('[data-testid="launch-signal-efficient-multimodal-video-and-diffusion"]')
                    page.wait_for_selector('[data-testid="mission-artifact-viewer"]')
                    page.wait_for_timeout(350)
                    launched_art = page.text_content('[data-testid="mission-artifact-viewer"]') or ""
                    assert "fastgen-visual-runtime" in launched_art, f"Expected launched visual mission artifact, got {launched_art[:80]}"

                    # Interactive check 9: Production Acceptance Preflight Gate
                    page.wait_for_selector('[data-testid="preflight-gate-card"]')
                    page.click('[data-testid="btn-run-preflight"]')
                    page.wait_for_selector('[data-testid="preflight-receipt"]')
                    pf_status = (page.text_content('[data-testid="preflight-status-pill"]') or "").strip()
                    assert "BLOCKED_FOR_PRODUCTION_ACCEPTANCE" in pf_status, f"Expected blocked preflight status in local E2E, got {pf_status}"

                    # Interactive check 10: Platform Journey Bar, Cmd+K Command Palette, URL routing, Replay & Drift Feedback to Atlas
                    page.wait_for_selector('[data-testid="platform-journey-bar"]')
                    assert page.locator('a.skip-link[href="#main-workspace"]').count() == 1
                    assert page.locator('[data-testid="roofline-api-status"][aria-live="polite"]').count() == 1
                    page.click('[data-testid="btn-open-command-palette"]')
                    page.wait_for_selector('[data-testid="command-palette"]')
                    page.fill('[data-testid="command-palette-input"]', "ElasticServe")
                    page.press('[data-testid="command-palette-input"]', "Enter")
                    page.wait_for_selector('[data-tab="serving"].active')
                    assert "tab=serving" in page.url, f"Expected URL-synced tab=serving, got {page.url}"
                    page.go_back()
                    page.wait_for_selector('[data-tab="mission"].active')
                    page.wait_for_load_state("networkidle")

                    # Provenance Replay Drawer + Propose Drift Feedback to Atlas (?drift_b64= return link)
                    page.wait_for_selector('[data-testid="audit-ledger-table"]')
                    page.locator('[data-testid^="btn-inspect-run-"]').first.click()
                    page.wait_for_selector('[data-testid="audit-replay-drawer"]')
                    page.click('[data-testid="btn-propose-drift-from-replay"]')
                    page.wait_for_selector('[data-testid="drift-feedback-composer"]')
                    page.click('[data-testid="btn-submit-drift-feedback"]')
                    page.wait_for_selector('[data-testid="drift-proposal-result"]')
                    page.wait_for_load_state("networkidle")
                    drift_href = page.locator('[data-testid="btn-open-atlas-drift-review"]').get_attribute("href") or ""
                    assert "/blind?drift_b64=" in drift_href, f"Expected Atlas Blinded Review drift_b64 link, got {drift_href}"

                    # Verify real @mehtama1234/signal-desk-ui boards render cleanly inside RooflineOS
                    page.click('[data-testid="btn-toggle-scledger-board"]')
                    page.wait_for_selector('[data-testid="signal-desk-scledger-board"]')
                    page.click('[data-testid="btn-toggle-evsealed-board"]')
                    page.wait_for_selector('[data-testid="signal-desk-evsealed-board"]')

                assert not console_errors, f"Console errors on {label}: {console_errors}"
                assert not failed_reqs, f"Failed requests on {label}: {failed_reqs}"
                print(f"PASS E2E [{label}]: all 7 workspaces, light+dark, 0 console errors, 0 failed API calls, 0 overflows")
                ctx.close()
            browser.close()
        print("ALL ROOFLINEOS E2E CHECKS PASSED!")
        return 0
    finally:
        back.terminate()
        front.terminate()
        back.wait(timeout=5)
        front.wait(timeout=5)
        for suffix in ("", "-wal", "-shm"):
            Path(str(db_path) + suffix).unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
