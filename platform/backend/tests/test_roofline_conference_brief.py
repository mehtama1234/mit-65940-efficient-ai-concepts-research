"""Tests for RooflineOS hardware-track conference whitepaper and 10-slide keynote deck."""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
SCRIPT_PATH = REPO_ROOT / "scripts" / "build_roofline_conference_brief.py"
WHITEPAPER_PATH = REPO_ROOT / "docs" / "ROOFLINEOS_CONFERENCE_WHITEPAPER.md"
DECK_PATH = REPO_ROOT / "docs" / "ROOFLINEOS_KEYNOTE_DECK.md"

BANNED_CLICHES = (
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "synergy",
)

BANNED_ANALOGIES = (
    "chef",
    "kitchen",
    "pantry",
    "restaurant",
    "vases",
    "workbench",
    "index cards",
    "imagine a ",
    "like a ",
)

BANNED_VAGUE_WORDS = (
    "works better",
    "more robust",
    "more efficient",
    "better performance",
    "higher accuracy",
    "more scalable",
)

HARDWARE_FAMILIES = (
    "ElasticServe",
    "BitSmith",
    "TinyForge",
    "ClusterCoPilot",
    "FastGen",
)


def test_conference_brief_files_exist() -> None:
    assert WHITEPAPER_PATH.is_file(), f"Missing whitepaper at {WHITEPAPER_PATH}"
    assert DECK_PATH.is_file(), f"Missing keynote deck at {DECK_PATH}"


def test_zero_banned_cliches_analogies_vague_words_and_claims_allowed_false() -> None:
    for path in (WHITEPAPER_PATH, DECK_PATH):
        text = path.read_text(encoding="utf-8")
        lowered = text.lower()
        for cliche in BANNED_CLICHES:
            assert cliche not in lowered, f"{path.name} contains banned cliche: {cliche}"
        for analogy in BANNED_ANALOGIES:
            assert analogy not in lowered, f"{path.name} contains banned analogy: {analogy}"
        for vague in BANNED_VAGUE_WORDS:
            assert vague not in lowered, f"{path.name} contains vague circular phrase: {vague}"
        assert "claims_allowed: false" in lowered, f"{path.name} missing claims_allowed: false"
        assert not re.search(r"claims_allowed[\"']?\s*[:=]\s*true", lowered), (
            f"{path.name} must never set claims_allowed to true"
        )


def test_all_five_hardware_families_present() -> None:
    for path in (WHITEPAPER_PATH, DECK_PATH):
        text = path.read_text(encoding="utf-8")
        for family in HARDWARE_FAMILIES:
            assert family in text, f"{path.name} missing hardware family {family}"


def test_whitepaper_required_sections_and_contracts() -> None:
    text = WHITEPAPER_PATH.read_text(encoding="utf-8")
    assert "The Memory Wall & Roofline Physics" in text
    assert "Fail-Closed Preflight Gate & Governed Canary Rollback" in text
    assert "?handoff_b64=" in text
    assert "?drift_b64=" in text
    assert "What This Whitepaper Does Not Show" in text
    assert "Three External `HOLD` Gates" in text
    assert "h100_sxm_80gb" in text
    assert "b200_192gb" in text
    assert "cortex_m7_256kb" in text
    assert text.count("**Why this is a problem:**") == 5
    assert text.count("**Why it is hard:**") == 5
    assert text.count("**What physically changes and why it works:**") == 5
    assert text.count("**What test proves it wrong:**") == 5


def test_keynote_deck_has_10_slides_with_speaker_notes() -> None:
    text = DECK_PATH.read_text(encoding="utf-8")
    assert text.startswith("---\n"), "Keynote deck must begin with Marp/Reveal YAML frontmatter"
    parts = text.split("\n---\n")
    slides = parts[1:]
    assert len(slides) == 10, f"Expected exactly 10 keynote slides, found {len(slides)}"
    for idx, slide in enumerate(slides, start=1):
        assert "Speaker Notes:" in slide, f"Slide {idx} is missing Speaker Notes"
    assert "2.5D Roofline Diagram Spec" in text
    assert "What This Deck Does Not Show" in text


def test_generator_verify_cli_exits_zero() -> None:
    proc = subprocess.run(
        [sys.executable, str(SCRIPT_PATH), "--verify"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, f"--verify failed: {proc.stdout}\n{proc.stderr}"
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["claims_allowed"] is False
    assert payload["banned_cliches_found"] == 0
    assert payload["banned_analogies_found"] == 0
    assert payload["vague_words_found"] == 0
    assert payload["errors"] == []


def test_zero_background_plain_language_explanations() -> None:
    wp = WHITEPAPER_PATH.read_text(encoding="utf-8")
    deck = DECK_PATH.read_text(encoding="utf-8")
    for text in (wp, deck):
        assert "billions of fixed numbers (called weights)" in text or "billions of fixed numbers (weights)" in text
        assert "large storage area" in text
        assert "fast calculator" in text
        assert "99.66%" in text
        assert "short-term notes of earlier words" in text
        assert "4 binary digits" in text
        assert "4x4" in text

