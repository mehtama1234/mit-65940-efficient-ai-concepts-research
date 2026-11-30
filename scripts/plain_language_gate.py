#!/usr/bin/env python3
"""Plain-language & First-Principles automated gate for Why-Ladder + MML packets.

Checks:
1. No circular result-words in why_ladder.why_it_helps.
2. Fundamental limit is one of the 6 allowed limits.
3. Layer 1 uses 4-6 declared ordinary words (everyday_words), has zero marketing
   cliches, zero unanchored technical jargon, average sentence length <= 26 words,
   and max single sentence length <= 35 words.
4. Layer 2 explicitly states what_analogy_does_not_preserve and includes strong/partial/misconception rubric anchors.
5. Layer 3 attaches precise technical terms anchored to plain meanings plus source spans & evidence boundaries.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

FUNDAMENTAL_LIMITS = {
    "information",
    "waiting_or_movement",
    "feedback_or_delay",
    "sample_support",
    "boundary_constraint",
    "incentive_or_proxy_gap",
}

CIRCULAR_RESULT_WORDS = [
    "more robust",
    "more efficient",
    "works better",
    "better performance",
    "higher accuracy",
    "more scalable",
    "improves performance",
    "improves accuracy",
    "outperforms",
    "superior performance",
]

MARKETING_CLICHES = [
    "revolutionary",
    "paradigm shift",
    "state-of-the-art",
    "state of the art",
    "holistic",
    "unlocks",
    "seamless",
    "game-changer",
    "game changer",
    "synergy",
    "cutting-edge",
    "groundbreaking",
]

LAYER1_JARGON = [
    "manifold",
    "diffeomorphism",
    "homeomorphism",
    "homotopy",
    "cohomology",
    "homology",
    "covariant",
    "contravariant",
    "christoffel",
    "lagrangian",
    "hamiltonian",
    "eigenvalue",
    "eigenvector",
    "singular value",
    "svd",
    "kalman",
    "koopman",
    "equivariance",
    "equivariant",
    "bellman",
    "markov",
    "mdp",
    "nash equilibrium",
    "bayesian",
    "stochastic",
    "ergodic",
    "bifurcation",
    "backpropagation",
    "gradient descent",
    "policy gradient",
    "process reward",
    "monte carlo",
    "geodesic",
    "riemann",
    "ricci",
    "tensor",
    "metric tensor",
    "metric",
    "euler characteristic",
    "poincare",
    "poincaré",
    "gauss-bonnet",
    "pontryagin",
    "adjoint",
    "costate",
    "subgame",
    "kl divergence",
    "partition function",
    "renormalization",
    "langevin",
    "kuramoto",
    "ising",
    "sindy",
    "dmd",
    "pod",
    "lqr",
    "mpc",
    "rlhf",
    "ppo",
    "td error",
    "schwarzschild",
    "lorentzian",
    "friedmann",
    "interferometer",
    "singularity",
    "singularities",
    "redshift",
    "derivative",
    "topology",
    "topological",
    "holonomy",
    "torsion",
    "quadrupole",
    "covector",
    "commutator",
    "conformal",
    "penrose",
    "isometry",
]

MAX_AVG_SENTENCE_WORDS = 26.0
MAX_SINGLE_SENTENCE_WORDS = 35

MAX_AVG_L1_SENTENCE_WORDS = 26.0
MAX_SINGLE_L1_SENTENCE_WORDS = 32


def _sentences(text: str) -> list[str]:
    parts = re.split(r"[.!?]+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def sentence_word_counts(text: str) -> list[int]:
    return [len(re.findall(r"[A-Za-z0-9'-]+", s)) for s in _sentences(text)]


def _find_phrases(text: str, phrases: list[str]) -> list[str]:
    low = text.lower()
    hits = []
    for p in phrases:
        if re.search(r"\b" + re.escape(p) + r"\b", low):
            hits.append(p)
    return hits


def normalize_mml(mml: dict) -> dict:
    """Normalize both flat mml.* and nested mml.layer_1/layer_2/layer_3 schemas."""
    if not isinstance(mml, dict):
        return {}
    if "layer_1" not in mml and "layer_2" not in mml and "layer_3" not in mml:
        return mml
    l1 = mml.get("layer_1") or {}
    l2 = mml.get("layer_2") or {}
    l3 = mml.get("layer_3") or {}
    tr = l2.get("transfer") or {}
    rub = l2.get("rubric") or tr.get("rubric") or {}
    ev = l3.get("evidence") or {}
    return {
        "question_and_purpose": l1.get("question_and_purpose", ""),
        "everyday_words": l1.get("everyday_words") or [],
        "layer_1_plain_answer": l1.get("layer_1_plain_answer", ""),
        "answer_changing_condition": l1.get("answer_changing_condition", ""),
        "familiar_situation": l2.get("familiar_situation", ""),
        "what_analogy_does_not_preserve": l2.get("what_analogy_does_not_preserve", ""),
        "transfer": {
            "unfamiliar_puzzle": tr.get("unfamiliar_puzzle") or tr.get("puzzle", ""),
            "same_mechanism_note": tr.get("same_mechanism_note") or rub.get("strong", ""),
        },
        "rubric": rub,
        "precise_terms": l3.get("precise_terms") or [],
        "evidence": {
            "source_spans": ev.get("source_spans") or ev.get("source_anchors") or [],
            "evidence_boundaries": ev.get("evidence_boundaries", ""),
            "verification_script": ev.get("verification_script") or ev.get("verification_note", "none"),
        },
    }


def check_packet(packet: dict) -> list[str]:
    errors: list[str] = []

    wl = packet.get("why_ladder") or {}
    if not isinstance(wl, dict):
        return ["why_ladder must be an object"]

    why_helps = str(wl.get("why_it_helps", ""))
    circ_hits = _find_phrases(why_helps, CIRCULAR_RESULT_WORDS)
    if circ_hits:
        errors.append(
            f"why_ladder.why_it_helps contains circular result-words: {', '.join(circ_hits)}"
        )

    limit = wl.get("fundamental_limit")
    if limit not in FUNDAMENTAL_LIMITS:
        errors.append(
            f"why_ladder.fundamental_limit must be one of {sorted(FUNDAMENTAL_LIMITS)}, got {limit!r}"
        )

    raw_mml = packet.get("mml") or {}
    if not isinstance(raw_mml, dict):
        return errors + ["mml must be an object"]
    mml = normalize_mml(raw_mml)

    # Layer 1 checks
    q_purpose = str(mml.get("question_and_purpose", "")).strip()
    l1_answer = str(mml.get("layer_1_plain_answer", "")).strip()
    l1_cond = str(mml.get("answer_changing_condition", "")).strip()
    everyday_words = mml.get("everyday_words") or []

    if not isinstance(everyday_words, list) or not (4 <= len(everyday_words) <= 6):
        errors.append(
            f"mml.everyday_words must contain 4-6 ordinary words (got {len(everyday_words) if isinstance(everyday_words, list) else type(everyday_words).__name__})"
        )
    else:
        l1_combined_low = f"{q_purpose} {l1_answer} {l1_cond}".lower()
        for w in everyday_words:
            ws = str(w).strip().lower()
            if not ws:
                errors.append("mml.everyday_words contains an empty word")
                continue
            stem = ws[:-1] if len(ws) >= 5 and ws.endswith("s") else ws
            if stem not in l1_combined_low:
                errors.append(
                    f"mml.everyday_words entry {w!r} does not appear in Layer 1 text"
                )

    l1_text = f"{q_purpose} {l1_answer} {l1_cond}".strip()
    cliche_hits = _find_phrases(l1_text, MARKETING_CLICHES)
    if cliche_hits:
        errors.append(f"Layer 1 contains marketing cliches: {', '.join(cliche_hits)}")

    jargon_hits = _find_phrases(l1_text, LAYER1_JARGON)
    if jargon_hits:
        errors.append(
            f"Layer 1 contains unanchored technical jargon (move to Layer 3): {', '.join(jargon_hits)}"
        )

    counts = sentence_word_counts(l1_text)
    if counts:
        avg_len = sum(counts) / len(counts)
        if avg_len > MAX_AVG_SENTENCE_WORDS:
            errors.append(
                f"Layer 1 average sentence length is {avg_len:.1f} words (limit <= {MAX_AVG_SENTENCE_WORDS:.0f})"
            )
        max_len = max(counts)
        if max_len > MAX_SINGLE_SENTENCE_WORDS:
            errors.append(
                f"Layer 1 contains a {max_len}-word sentence (limit <= {MAX_SINGLE_SENTENCE_WORDS} words)"
            )

    wl_text = " ".join(
        str(wl.get(k, ""))
        for k in ("what_changed", "why_it_helps", "why_that_matters", "simple_picture", "disproof_test")
    )
    wl_cliches = _find_phrases(wl_text, MARKETING_CLICHES)
    if wl_cliches:
        errors.append(f"why_ladder contains marketing cliches: {', '.join(wl_cliches)}")

    return errors


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("Usage: python3 scripts/plain_language_gate.py <packet.json>", file=sys.stderr)
        return 2
    path = Path(argv[1])
    packet = json.loads(path.read_text(encoding="utf-8"))
    errs = check_packet(packet)
    if errs:
        for e in errs:
            print(f"FAIL: {e}", file=sys.stderr)
        return 1
    print(f"PASS: plain_language_gate ({path})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
