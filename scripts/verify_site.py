#!/usr/bin/env python3
"""Verify Signal Desk site manifest hashes, local links, zero external CDN leaks, and editorial guardrails."""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"

BANNED_CLICHES = [
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
]


def main() -> int:
    errors: list[str] = []
    manifest_path = SITE / "manifest.json"
    if not manifest_path.exists():
        print("FAIL: site/manifest.json missing")
        return 1
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    for rel, expected_sha in manifest["files"].items():
        p = SITE / rel
        if not p.exists():
            errors.append(f"Missing manifest file: {rel}")
            continue
        actual_sha = hashlib.sha256(p.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            errors.append(f"SHA mismatch for {rel}")
        text = p.read_text(encoding="utf-8")
        if re.search(r"https?://(cdn\.|fonts\.googleapis|unpkg\.com|cdnjs\.)", text, re.I):
            errors.append(f"External CDN URL found in {rel}")
        low = text.lower()
        for cliche in BANNED_CLICHES:
            if cliche in low:
                errors.append(f"Banned cliché '{cliche}' found in {rel}")
        for m in re.finditer(r'(?:href|src)="([^"#?]+)"', text):
            target = m.group(1)
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            if not (SITE / target).exists():
                errors.append(f"Broken local asset/link in {rel}: {target}")
    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    print(f"PASS: verify_site ({len(manifest['files'])} files, 0 broken links, 0 CDN leaks, 0 clichés)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
