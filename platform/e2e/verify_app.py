#!/usr/bin/env python3
"""Playwright E2E verification for RooflineOS across all 6 workspaces, desktop+mobile, light+dark."""
from __future__ import annotations

import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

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


def main() -> int:
    back = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=BACKEND,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    front = subprocess.Popen(
        ["npx", "vite", "preview", "--host", "127.0.0.1", "--port", "4173"],
        cwd=FRONTEND,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_http("http://127.0.0.1:8000/api/v1/health")
        wait_http("http://127.0.0.1:4173/")

        with sync_playwright() as p:
            browser = p.chromium.launch()
            for label, vp in [("desktop", {"width": 1280, "height": 800}), ("mobile", {"width": 390, "height": 844})]:
                ctx = browser.new_context(viewport=vp)
                page = ctx.new_page()
                console_errors: list[str] = []
                failed_reqs: list[str] = []
                page.on("console", lambda m: console_errors.append(m.text) if m.type == "error" else None)
                page.on("requestfailed", lambda r: failed_reqs.append(f"{r.method} {r.url}"))

                page.goto("http://127.0.0.1:4173/", wait_until="networkidle")
                for theme in ("dark", "light"):
                    if theme == "light":
                        page.click(".theme-btn")
                    for tab in ("mission", "serving", "quant", "edge", "cluster", "knowledge"):
                        page.click(f'button[data-tab="{tab}"]')
                        page.wait_for_timeout(250)
                        overflow = page.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 2")
                        assert not overflow, f"Horizontal overflow on {label}/{theme}/{tab}"

                # Interactive check 1: TinyForge MCUNetV2 patch toggle flips peak SRAM >256 -> <=256
                if label == "desktop":
                    page.click('button[data-tab="edge"]')
                    page.wait_for_selector("#edge-peak-sram")
                    before_txt = page.text_content("#edge-peak-sram") or ""
                    before_kb = float(before_txt.replace("KB", "").strip())
                    assert before_kb > 256.0, f"Expected full-frame overflow > 256 KB, got {before_kb}"
                    page.click("#toggle-mcunet-patch")
                    page.wait_for_timeout(350)
                    after_txt = page.text_content("#edge-peak-sram") or ""
                    after_kb = float(after_txt.replace("KB", "").strip())
                    assert after_kb <= 256.0, f"Expected MCUNetV2 patch <= 256 KB, got {after_kb}"

                    # Interactive check 2: ElasticServe SSE live replay receives ticks
                    page.click('button[data-tab="serving"]')
                    page.wait_for_timeout(250)
                    page.click("button.btn-primary")
                    page.wait_for_timeout(1200)
                    rows = page.locator("tbody tr").count()
                    assert rows >= 3, f"Expected SSE ticks in ElasticServe table, got {rows}"

                assert not console_errors, f"Console errors on {label}: {console_errors}"
                assert not failed_reqs, f"Failed requests on {label}: {failed_reqs}"
                print(f"PASS E2E [{label}]: all 6 workspaces, light+dark, 0 console errors, 0 failed API calls, 0 overflows")
                ctx.close()
            browser.close()
        print("ALL ROOFLINEOS E2E CHECKS PASSED!")
        return 0
    finally:
        back.terminate()
        front.terminate()
        back.wait(timeout=5)
        front.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
