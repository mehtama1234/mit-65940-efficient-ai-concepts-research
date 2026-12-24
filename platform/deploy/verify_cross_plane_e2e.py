#!/usr/bin/env python3
"""Live Cross-Plane Production E2E Smoke Verifier for RooflineOS.

Starts the RooflineOS FastAPI server in single-container production mode
(serving the built React Studio from ``platform/frontend/dist/``) on an
ephemeral local port with an isolated SQLite WAL database, and verifies:

1. ``GET /api/v1/ready`` returns HTTP 200 with ``status == "ready"``,
   ``journal_mode == "wal"``, non-empty ``X-Request-Id``,
   ``X-Content-Type-Options == "nosniff"``, and ``X-Frame-Options == "DENY"``.
2. Headless Chromium (``--disable-dev-shm-usage``) visiting ``/`` at desktop
   (``1280x800``) and mobile (``375x812``) viewports shows
   ``roofline-readiness-pill`` displaying ``ready``, 0 console errors,
   0 page errors, 0 failed API calls, and 0 horizontal overflow
   (``scrollWidth <= clientWidth + 2``).
3. Headless Chromium visiting ``/?handoff_b64=<golden_MissionSpec>`` (with
   ``claims_allowed: false``) populates the incoming Atlas MissionSpec handoff
   banner (``source-bound-compile``) cleanly with zero errors.
"""
from __future__ import annotations

import base64
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, sync_playwright

DEPLOY_DIR = Path(__file__).resolve().parent
PLATFORM_DIR = DEPLOY_DIR.parent
REPO_ROOT = PLATFORM_DIR.parent
FRONTEND_DIST = PLATFORM_DIR / "frontend" / "dist"


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait_ready(
    url: str,
    proc: subprocess.Popen[bytes],
    timeout: float = 20.0,
) -> tuple[int, dict[str, str], dict[str, Any]]:
    deadline = time.monotonic() + timeout
    last_error: str | None = None
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"RooflineOS server exited early with code {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=2.0) as resp:
                status = int(resp.status)
                headers = {k.lower(): v for k, v in resp.headers.items()}
                body = json.loads(resp.read().decode("utf-8"))
                if status == 200:
                    return status, headers, body
                last_error = f"HTTP {status}: {body}"
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}"
        except Exception as exc:
            last_error = str(exc)
        time.sleep(0.2)
    raise RuntimeError(f"Timed out waiting for {url} to return 200 (last error: {last_error})")


def _verify_ready_endpoint(
    status: int,
    headers: dict[str, str],
    payload: dict[str, Any],
) -> None:
    assert status == 200, f"Expected HTTP 200 from /api/v1/ready, got {status}"
    assert payload.get("status") == "ready", f"Expected status=='ready', got {payload!r}"
    assert payload.get("journal_mode") == "wal", f"Expected journal_mode=='wal', got {payload!r}"

    request_id = headers.get("x-request-id", "").strip()
    assert request_id, f"Expected non-empty X-Request-Id header, got headers={headers!r}"
    assert headers.get("x-content-type-options") == "nosniff", (
        f"Expected X-Content-Type-Options=='nosniff', got {headers.get('x-content-type-options')!r}"
    )
    assert headers.get("x-frame-options") == "DENY", (
        f"Expected X-Frame-Options=='DENY', got {headers.get('x-frame-options')!r}"
    )
    print(
        "PASS: GET /api/v1/ready verified "
        f"(status=ready, journal_mode=wal, X-Request-Id={request_id}, "
        "X-Content-Type-Options=nosniff, X-Frame-Options=DENY)"
    )


def _golden_mission_spec_contract() -> dict[str, Any]:
    return {
        "mission_spec": {
            "contract_type": "MissionSpec",
            "contract_version": "1.0.0",
            "id": "mission:guide-floor:70b-int4-h100_sxm_80gb",
            "title": "Guide Floor Budget: 70B INT4 on 1x NVIDIA H100 SXM (80 GB HBM3)",
            "outcome": "Simulated 37.6 GB footprint - Memory-Bandwidth Bound (Decode); verify against hardware SLOs.",
            "workload": {
                "family": "serving",
                "profile": {
                    "profile_version": "rooflineos.serving.v1",
                    "hardware_id": "h100_sxm_80gb",
                    "model_params_b": 70,
                    "num_devices": 1,
                    "target_bits": 4,
                    "context_tokens": 32768,
                },
            },
            "constraints": [
                {"name": "ttft_ms", "operator": "lte", "value": 500, "unit": "ms", "hard_limit": True},
                {"name": "tpot_ms", "operator": "lte", "value": 35, "unit": "ms", "hard_limit": True},
            ],
        },
        "evidence_bundles": [
            {
                "contract_type": "EvidenceBundle",
                "contract_version": "1.0.0",
                "id": "evidence:guide-floor:h100_sxm_80gb",
                "source": "frontier-signal-atlas/platform/frontend/src/components/floor/HardwareBudgetSimulator.tsx",
                "claims_allowed": False,
            }
        ],
    }


def _attach_error_collectors(page: Any) -> tuple[list[str], list[str], list[str]]:
    console_errors: list[str] = []
    page_errors: list[str] = []
    failed_api_calls: list[str] = []

    def on_console(msg: Any) -> None:
        if msg.type == "error":
            console_errors.append(msg.text)

    def on_page_error(exc: Any) -> None:
        page_errors.append(str(exc))

    def on_request_failed(req: Any) -> None:
        if "/api/" in req.url:
            failure = req.failure or "request failed"
            failed_api_calls.append(f"{req.method} {req.url} ({failure})")

    def on_response(resp: Any) -> None:
        if "/api/" in resp.url and resp.status >= 400:
            failed_api_calls.append(f"{resp.request.method} {resp.url} -> HTTP {resp.status}")

    page.on("console", on_console)
    page.on("pageerror", on_page_error)
    page.on("requestfailed", on_request_failed)
    page.on("response", on_response)
    return console_errors, page_errors, failed_api_calls


def _verify_studio_viewport(browser: Browser, base_url: str, label: str, width: int, height: int) -> None:
    context = browser.new_context(viewport={"width": width, "height": height})
    page = context.new_page()
    console_errors, page_errors, failed_api_calls = _attach_error_collectors(page)
    try:
        page.goto(f"{base_url}/", wait_until="networkidle")
        pill = page.locator('[data-testid="roofline-readiness-pill"]')
        pill.wait_for(state="visible", timeout=10_000)
        page.wait_for_function(
            """() => {
                const el = document.querySelector('[data-testid="roofline-readiness-pill"]');
                return Boolean(el && el.textContent && el.textContent.toLowerCase().includes('ready'));
            }""",
            timeout=10_000,
        )
        pill_text = (pill.text_content() or "").strip()
        assert "ready" in pill_text.lower(), f"[{label}] Expected readiness pill to contain 'ready', got {pill_text!r}"

        overflow = page.evaluate(
            """() => ({
                scrollWidth: document.documentElement.scrollWidth,
                clientWidth: document.documentElement.clientWidth,
            })"""
        )
        scroll_width = int(overflow["scrollWidth"])
        client_width = int(overflow["clientWidth"])
        assert scroll_width <= client_width + 2, (
            f"[{label}] Horizontal overflow detected: scrollWidth={scroll_width} > clientWidth+2={client_width + 2}"
        )

        assert not console_errors, f"[{label}] Console errors detected: {console_errors}"
        assert not page_errors, f"[{label}] Page errors detected: {page_errors}"
        assert not failed_api_calls, f"[{label}] Failed API calls detected: {failed_api_calls}"
        print(
            f"PASS: / verified at {label} ({width}x{height}) "
            f"[pill={pill_text!r}, scrollWidth={scroll_width}<=clientWidth={client_width}, "
            "0 console/page/API errors]"
        )
    finally:
        context.close()


def _verify_atlas_handoff_banner(browser: Browser, base_url: str) -> None:
    golden_contract = _golden_mission_spec_contract()
    raw_json = json.dumps(golden_contract, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    handoff_b64 = base64.urlsafe_b64encode(raw_json).decode("ascii").rstrip("=")

    context = browser.new_context(viewport={"width": 1280, "height": 800})
    page = context.new_page()
    console_errors, page_errors, failed_api_calls = _attach_error_collectors(page)
    try:
        page.goto(f"{base_url}/?handoff_b64={handoff_b64}", wait_until="networkidle")
        banner = page.locator('[data-testid="source-bound-compile"]')
        banner.wait_for(state="visible", timeout=10_000)

        input_box = page.locator('[data-testid="source-bound-compile-input"]')
        input_box.wait_for(state="visible", timeout=10_000)
        page.wait_for_function(
            """() => {
                const el = document.querySelector('[data-testid="source-bound-compile-input"]');
                return Boolean(el && el.value && el.value.trim().length > 0);
            }""",
            timeout=10_000,
        )

        hydrated = json.loads(input_box.input_value())
        assert hydrated == golden_contract, f"Handoff banner payload mismatch: {hydrated!r}"
        assert hydrated["mission_spec"]["contract_type"] == "MissionSpec"
        assert hydrated["evidence_bundles"][0]["claims_allowed"] is False

        alert_count = banner.locator('[role="alert"]').count()
        assert alert_count == 0, f"Unexpected error alert inside source-bound-compile banner (count={alert_count})"
        assert not console_errors, f"[handoff] Console errors detected: {console_errors}"
        assert not page_errors, f"[handoff] Page errors detected: {page_errors}"
        assert not failed_api_calls, f"[handoff] Failed API calls detected: {failed_api_calls}"
        print(
            "PASS: /?handoff_b64= golden MissionSpec (claims_allowed=false) hydrated "
            "source-bound-compile banner with 0 console/page/API errors"
        )
    finally:
        context.close()


def run_cross_plane_e2e() -> None:
    if not (FRONTEND_DIST / "index.html").is_file():
        raise RuntimeError(
            f"Built React Studio not found at {FRONTEND_DIST / 'index.html'}. "
            "Run `npm run build` in platform/frontend first."
        )

    port = int(os.environ.get("ROOFLINEOS_E2E_PORT", "0")) or _free_port()
    base_url = f"http://127.0.0.1:{port}"

    with tempfile.TemporaryDirectory(prefix="roofline-cross-plane-e2e-") as tmp_dir:
        db_path = Path(tmp_dir) / "roofline.db"
        server_env = {
            **os.environ,
            "ROOFLINE_DB_PATH": str(db_path),
            "PLATFORM_ENVIRONMENT": "local",
            "PLATFORM_AUTH_LOCAL_FIXTURE": "true",
        }
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
            ],
            cwd=PLATFORM_DIR / "backend",
            env=server_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            status, headers, payload = _wait_ready(f"{base_url}/api/v1/ready", proc=server)
            _verify_ready_endpoint(status, headers, payload)

            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(
                    headless=True,
                    args=["--disable-dev-shm-usage"],
                )
                try:
                    _verify_studio_viewport(browser, base_url, "desktop", 1280, 800)
                    _verify_studio_viewport(browser, base_url, "mobile", 375, 812)
                    _verify_atlas_handoff_banner(browser, base_url)
                finally:
                    browser.close()
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)


def main() -> int:
    run_cross_plane_e2e()
    print("ALL CROSS-PLANE E2E SMOKE CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
