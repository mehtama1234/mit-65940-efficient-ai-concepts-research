#!/usr/bin/env python3
"""Unified Dual-Repo Stack & Zero-Copy-Paste Deep-Link Handoff Verifier.

Validates:
1. `platform/deploy/docker-compose.unified.yml` service graph, fail-closed required secrets,
   and localhost-only gateway binding (`127.0.0.1:8090:8090`).
2. `platform/deploy/Caddyfile` route mapping (`/atlas/*`, `/router/*`, `/grafana/*`, and `/`).
3. Live zero-copy-paste `?handoff_b64=` deep-link hydration in Chromium Playwright against
   RooflineOS Mission Control (`source-bound-compile-input` auto-populated without pasting).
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
import urllib.request
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

DEPLOY_DIR = Path(__file__).resolve().parent
PLATFORM_DIR = DEPLOY_DIR.parent
REPO_ROOT = PLATFORM_DIR.parent


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _wait_http(url: str, timeout: float = 20.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status < 500:
                    return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError(f"Timed out waiting for {url}")


def verify_static_deploy_contracts() -> None:
    compose_raw = (DEPLOY_DIR / "docker-compose.unified.yml").read_text(encoding="utf-8")
    compose = yaml.safe_load(compose_raw)
    required_services = {
        "gateway",
        "rooflineos-studio",
        "roofline-router",
        "atlas-postgres",
        "atlas-redis",
        "atlas-backend",
        "prometheus",
        "grafana",
    }
    missing = required_services - set(compose["services"].keys())
    assert not missing, f"Missing unified Compose services: {sorted(missing)}"
    assert compose["services"]["gateway"]["ports"] == ["127.0.0.1:8090:8090"], "Gateway must bind localhost only"
    for secret_var in (
        "POSTGRES_PASSWORD:?",
        "GRAFANA_ADMIN_PASSWORD:?",
        "PLATFORM_AUTH_ISSUER:?",
        "PLATFORM_AUTH_JWKS_URL:?",
        "ROOFLINEOS_COMPILE_CSRF_SECRET:?",
    ):
        assert secret_var in compose_raw, f"Fail-closed secret requirement missing: {secret_var}"

    caddy = (DEPLOY_DIR / "Caddyfile").read_text(encoding="utf-8")
    for route in ("handle_path /atlas/*", "handle_path /router/*", "handle /grafana/*", "reverse_proxy rooflineos-studio:8000"):
        assert route in caddy, f"Missing Caddy route rule: {route}"
    print("PASS: unified Compose & Caddyfile contracts verified (8 services, fail-closed secrets, localhost gateway)")


def verify_deeplink_handoff_in_browser() -> None:
    api_port = _free_port()
    front_port = _free_port()
    sample_contract = {
        "mission_spec": {
            "contract_type": "MissionSpec",
            "contract_version": "1.0.0",
            "id": "mission:deeplink-smoke",
            "title": "Atlas Direct Deep-Link Handoff Smoke",
        },
        "evidence_bundles": [
            {
                "contract_type": "EvidenceBundle",
                "contract_version": "1.0.0",
                "id": "evidence:deeplink-smoke",
            }
        ],
    }
    b64 = base64.urlsafe_b64encode(json.dumps(sample_contract, separators=(",", ":")).encode("utf-8")).decode("ascii").rstrip("=")

    with tempfile.TemporaryDirectory(prefix="unified-deeplink-") as tmp:
        back = subprocess.Popen(
            [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)],
            cwd=PLATFORM_DIR / "backend",
            env={**os.environ, "ROOFLINE_DB_PATH": str(Path(tmp) / "roofline.db")},
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        front_env = {**os.environ, "ROOFLINEOS_E2E_API_PORT": str(api_port)}
        front = subprocess.Popen(
            [str(PLATFORM_DIR / "frontend/node_modules/.bin/vite"), "preview", "--host", "127.0.0.1", "--port", str(front_port), "--strictPort"],
            cwd=PLATFORM_DIR / "frontend",
            env=front_env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        try:
            _wait_http(f"http://127.0.0.1:{api_port}/api/v1/health")
            _wait_http(f"http://127.0.0.1:{front_port}/")
            with sync_playwright() as p:
                browser = p.chromium.launch()
                page = browser.new_page(viewport={"width": 1280, "height": 800})
                page.goto(f"http://127.0.0.1:{front_port}/?handoff_b64={b64}", wait_until="networkidle")
                page.wait_for_selector('[data-testid="source-bound-compile-input"]')
                hydrated = json.loads(page.locator('[data-testid="source-bound-compile-input"]').input_value())
                assert hydrated == sample_contract, f"Deep-link hydration mismatch: {hydrated}"
                page.wait_for_selector('[data-testid="platform-journey-bar"]')
                page.click('[data-testid="btn-open-command-palette"]')
                page.wait_for_selector('[data-testid="command-palette"]')
                page.fill('[data-testid="command-palette-input"]', "BitSmith")
                page.press('[data-testid="command-palette-input"]', "Enter")
                page.wait_for_selector('[data-tab="quant"].active')
                assert "tab=quant" in page.url, f"Expected URL-synced tab=quant, got {page.url}"
                browser.close()
            print("PASS: zero-copy-paste ?handoff_b64= hydration, journey bar, Cmd+K palette & URL routing verified in Chromium")
        finally:
            front.terminate()
            back.terminate()
            front.wait(timeout=5)
            back.wait(timeout=5)


def main() -> int:
    verify_static_deploy_contracts()
    verify_deeplink_handoff_in_browser()
    print("ALL UNIFIED STACK & DEEPLINK CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
