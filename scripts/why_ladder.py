#!/usr/bin/env python3
"""Repeatable First-Principles Research + MML CLI.

Subcommands:
- scaffold      Create a source-pinned draft packet (with SHA-256)
- validate      Validate a single packet against schema + plain_language_gate
- validate-all  Recursively validate all packets in a directory (for CI)
- render        Render a validated packet to a Markdown brief
- audit         Audit a directory of packets (limit diversity, sentence stats, duplicates, review state)
- index         Generate a Markdown INDEX.md linking all rendered briefs in a directory
- review        Record a human Meaning Review decision (accept / revise / reject)
"""
from __future__ import annotations

import argparse
import collections
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from plain_language_gate import (  # noqa: E402
    FUNDAMENTAL_LIMITS,
    check_packet,
    normalize_mml,
    sentence_word_counts,
)

VALID_SCOPES = {"complete_source_read", "selected_sections_read", "unavailable"}
VALID_REVIEW_STATUSES = {
    "draft_awaiting_meaning_review",
    "accepted",
    "revised",
    "rejected",
}
PLACEHOLDER_MARKERS = ("TODO:", "FILL_ME", "<fill")


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _resolve_source(source: str, repo_root: Path) -> Path | None:
    if source.startswith(("http://", "https://")):
        return None
    p = Path(source)
    if p.is_absolute() and p.exists():
        return p
    cand = (repo_root / p).resolve()
    if cand.exists():
        return cand
    cand2 = Path.cwd() / p
    if cand2.exists():
        return cand2.resolve()
    return None


def cmd_scaffold(args: argparse.Namespace) -> int:
    repo_root = Path.cwd()
    resolved = _resolve_source(args.source, repo_root)
    if resolved is not None:
        sha = _sha256_file(resolved)
        try:
            src_recorded = str(resolved.relative_to(repo_root))
        except ValueError:
            src_recorded = str(resolved)
    else:
        if args.source.startswith(("http://", "https://")):
            sha = "url_reference"
            src_recorded = args.source
        else:
            print(f"ERROR: local source not found: {args.source}", file=sys.stderr)
            return 2

    packet = {
        "id": args.id,
        "title": args.title,
        "kind": args.kind,
        "provenance": {
            "source": src_recorded,
            "sha256": sha,
            "inspection_scope": "selected_sections_read",
        },
        "review_status": "draft_awaiting_meaning_review",
        "claims_allowed": False,
        "why_ladder": {
            "what_changed": "TODO: exact method, model, or design change in the source.",
            "why_it_helps": "TODO: immediate causal mechanism (no circular result-words).",
            "why_that_matters": "TODO: concrete physical, data, time, energy, or information limit removed.",
            "fundamental_limit": "information",
            "simple_picture": "TODO: concrete everyday physical or human picture anyone can visualize.",
            "disproof_test": "TODO: exact test or condition that would prove this explanation wrong.",
        },
        "mml": {
            "question_and_purpose": "TODO: everyday puzzle this topic answers.",
            "everyday_words": ["TODO_1", "TODO_2", "TODO_3", "TODO_4"],
            "layer_1_plain_answer": "TODO: plain answer using only everyday words (avg <= 26, max <= 35 words/sentence).",
            "answer_changing_condition": "TODO: the condition that flips the answer.",
            "familiar_situation": "TODO: recognizable everyday analogy.",
            "what_analogy_does_not_preserve": "TODO: exact boundary where the analogy breaks down.",
            "transfer": {
                "unfamiliar_puzzle": "TODO: same mechanism in a different surface setting.",
                "same_mechanism_note": "TODO: why the same fundamental limit governs the transfer case.",
            },
            "rubric": {
                "strong": "TODO: what a strong transfer answer names.",
                "partial": "TODO: what a partial answer gets right and misses.",
                "misconception": "TODO: the common surface-level mistake.",
            },
            "precise_terms": [
                {
                    "term": "TODO_TERM",
                    "plain_meaning": "TODO: plain everyday meaning anchored to Layer 1.",
                }
            ],
            "evidence": {
                "source_spans": ["TODO: exact section/heading/line or quote from source."],
                "evidence_boundaries": "TODO: what the source supports vs what it does not claim.",
                "verification_script": "none",
            },
        },
    }

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(packet, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"scaffolded {out} (source={src_recorded}, sha256={sha[:12]}...)")
    return 0


def _has_placeholder(val: str) -> bool:
    return any(m in val for m in PLACEHOLDER_MARKERS)


def validate_packet_file(packet_path: Path, repo_root: Path | None = None) -> list[str]:
    if repo_root is None:
        repo_root = Path.cwd()
    try:
        packet = json.loads(packet_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"invalid JSON in {packet_path}: {exc}"]

    errors: list[str] = []

    for req in ("id", "title", "kind", "provenance", "review_status", "why_ladder", "mml"):
        if req not in packet:
            errors.append(f"missing top-level key: {req}")

    if not str(packet.get("id", "")).strip():
        errors.append("id must be non-empty")
    if not str(packet.get("title", "")).strip():
        errors.append("title must be non-empty")

    rs = packet.get("review_status")
    ca = packet.get("claims_allowed")
    if rs not in VALID_REVIEW_STATUSES:
        errors.append(f"review_status must be one of {sorted(VALID_REVIEW_STATUSES)}, got {rs!r}")
    if rs != "accepted" and ca is not False:
        errors.append(f"claims_allowed must be false unless review_status is 'accepted' (got {rs!r})")

    prov = packet.get("provenance") or {}
    source = str(prov.get("source", "")).strip()
    sha = str(prov.get("sha256", "")).strip()
    scope = str(prov.get("inspection_scope", "")).strip()
    if not source:
        errors.append("provenance.source must be non-empty")
    if scope not in VALID_SCOPES:
        errors.append(f"provenance.inspection_scope must be one of {sorted(VALID_SCOPES)}, got {scope!r}")
    elif scope == "unavailable":
        errors.append("provenance.inspection_scope cannot be 'unavailable' for a validated packet")

    if source and not source.startswith(("http://", "https://")):
        resolved = _resolve_source(source, repo_root)
        if resolved is None:
            errors.append(f"provenance.source local file not found: {source}")
        else:
            actual_sha = _sha256_file(resolved)
            if sha != actual_sha:
                errors.append(
                    f"provenance.sha256 mismatch for {source}: expected {actual_sha[:12]}..., got {sha[:12]}..."
                )
    elif source and not sha:
        errors.append("provenance.sha256 must be non-empty")

    wl = packet.get("why_ladder") or {}
    for k in ("what_changed", "why_it_helps", "why_that_matters", "simple_picture", "disproof_test"):
        v = str(wl.get(k, "")).strip()
        if len(v) < 20:
            errors.append(f"why_ladder.{k} is too short (<20 chars)")
        if _has_placeholder(v):
            errors.append(f"why_ladder.{k} still contains a placeholder")
    if wl.get("fundamental_limit") not in FUNDAMENTAL_LIMITS:
        errors.append(f"why_ladder.fundamental_limit must be one of {sorted(FUNDAMENTAL_LIMITS)}")

    mml = normalize_mml(packet.get("mml") or {})
    for k in (
        "question_and_purpose",
        "layer_1_plain_answer",
        "answer_changing_condition",
        "familiar_situation",
        "what_analogy_does_not_preserve",
    ):
        v = str(mml.get(k, "")).strip()
        if len(v) < 20:
            errors.append(f"mml.{k} is too short (<20 chars)")
        if _has_placeholder(v):
            errors.append(f"mml.{k} still contains a placeholder")

    for w in (mml.get("everyday_words") or []):
        if _has_placeholder(str(w)):
            errors.append(f"mml.everyday_words contains placeholder: {w!r}")

    transfer = mml.get("transfer") or {}
    for k in ("unfamiliar_puzzle", "same_mechanism_note"):
        v = str(transfer.get(k, "")).strip()
        if len(v) < 20 or _has_placeholder(v):
            errors.append(f"mml.transfer.{k} must be filled (>=20 chars, no placeholder)")

    rubric = mml.get("rubric") or {}
    for k in ("strong", "partial", "misconception"):
        v = str(rubric.get(k, "")).strip()
        if len(v) < 15 or _has_placeholder(v):
            errors.append(f"mml.rubric.{k} must be filled (>=15 chars, no placeholder)")

    terms = mml.get("precise_terms") or []
    if not isinstance(terms, list) or len(terms) < 2:
        errors.append("mml.precise_terms must have at least 2 anchored technical terms")
    else:
        for i, item in enumerate(terms):
            t = str((item or {}).get("term", "")).strip()
            pm = str((item or {}).get("plain_meaning", "")).strip()
            if not t or not pm or _has_placeholder(t) or _has_placeholder(pm):
                errors.append(f"mml.precise_terms[{i}] must have non-placeholder term and plain_meaning")

    ev = mml.get("evidence") or {}
    spans = ev.get("source_spans") or []
    if not isinstance(spans, list) or not spans or any(_has_placeholder(str(s)) for s in spans):
        errors.append("mml.evidence.source_spans must be a non-empty list without placeholders")
    bounds = str(ev.get("evidence_boundaries", "")).strip()
    if len(bounds) < 20 or _has_placeholder(bounds):
        errors.append("mml.evidence.evidence_boundaries must be filled (>=20 chars, no placeholder)")

    errors.extend(check_packet(packet))
    return errors


def render_packet_markdown(p: dict) -> str:
    prov = p["provenance"]
    wl = p["why_ladder"]
    mml = normalize_mml(p["mml"])
    ev = mml["evidence"]

    lines = [
        f"# {p['title']}",
        "",
        f"> **Review status:** `{p['review_status']}` | **Claims allowed:** `{str(p['claims_allowed']).lower()}`",
        "",
        "## Provenance",
        "",
        f"- **Packet ID:** `{p['id']}`",
        f"- **Kind:** `{p['kind']}`",
        f"- **Source:** `{prov['source']}`",
        f"- **SHA-256:** `{prov['sha256']}`",
        f"- **Inspection scope:** `{prov['inspection_scope']}`",
        "",
        "## 5-Rung Why-Ladder",
        "",
        f"1. **What changed:** {wl['what_changed']}",
        f"2. **Why it helps:** {wl['why_it_helps']}",
        f"3. **Why that matters (`{wl['fundamental_limit']}` limit):** {wl['why_that_matters']}",
        f"4. **Simple picture:** {wl['simple_picture']}",
        f"5. **Disproof test:** {wl['disproof_test']}",
        "",
        "## MML Layer 1 — Everyday Words First",
        "",
        f"- **Everyday words:** {', '.join(f'`{w}`' for w in mml['everyday_words'])}",
        f"- **Question & purpose:** {mml['question_and_purpose']}",
        f"- **Plain answer:** {mml['layer_1_plain_answer']}",
        f"- **Answer-changing condition:** {mml['answer_changing_condition']}",
        "",
        "## MML Layer 2 — Analogy, Boundary & Transfer",
        "",
        f"- **Familiar situation:** {mml['familiar_situation']}",
        f"- **What the analogy does NOT preserve:** {mml['what_analogy_does_not_preserve']}",
        f"- **Unfamiliar transfer puzzle:** {mml['transfer']['unfamiliar_puzzle']}",
        f"- **Same mechanism:** {mml['transfer']['same_mechanism_note']}",
        "",
        "### Transfer Rubric",
        "",
        f"- **Strong:** {mml['rubric']['strong']}",
        f"- **Partial:** {mml['rubric']['partial']}",
        f"- **Misconception:** {mml['rubric']['misconception']}",
        "",
        "## MML Layer 3 — Precise Terms & Evidence",
        "",
        "| Formal term | Everyday anchor |",
        "|---|---|",
    ]
    for item in mml["precise_terms"]:
        lines.append(f"| **{item['term']}** | {item['plain_meaning']} |")

    lines.extend([
        "",
        "### Evidence Boundaries",
        "",
        f"- **Boundaries:** {ev['evidence_boundaries']}",
        f"- **Verification script:** `{ev.get('verification_script', 'none')}`",
        "- **Source spans:**",
    ])
    for sp in ev["source_spans"]:
        lines.append(f"  - {sp}")
    if p.get("review_note"):
        lines.extend(["", f"### Meaning Review Note", "", str(p["review_note"])])
    lines.append("")
    return "\n".join(lines)


def cmd_validate(args: argparse.Namespace) -> int:
    path = Path(args.packet)
    errs = validate_packet_file(path, Path.cwd())
    if errs:
        print(f"VALIDATION FAILED ({len(errs)} errors) for {path}:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print(f"PASS: {path}")
    return 0


def cmd_validate_all(args: argparse.Namespace) -> int:
    root_dir = Path(args.directory)
    packets = sorted(root_dir.rglob("*.json"))
    if not packets:
        print(f"ERROR: no JSON packets found under {root_dir}", file=sys.stderr)
        return 1
    failed = 0
    for jp in packets:
        errs = validate_packet_file(jp, Path.cwd())
        if errs:
            failed += 1
            print(f"FAIL: {jp} ({len(errs)} errors)", file=sys.stderr)
            for e in errs:
                print(f"  - {e}", file=sys.stderr)
    if failed:
        print(f"validate-all FAILED: {failed}/{len(packets)} packets failed", file=sys.stderr)
        return 1
    print(f"PASS: validate-all ({len(packets)}/{len(packets)} packets valid under {root_dir})")
    return 0


def cmd_render(args: argparse.Namespace) -> int:
    path = Path(args.packet)
    errs = validate_packet_file(path, Path.cwd())
    if errs:
        print(f"REFUSING TO RENDER invalid packet {path} ({len(errs)} errors):", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    p = json.loads(path.read_text(encoding="utf-8"))
    out = Path(args.out) if args.out else path.with_suffix(".md")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_packet_markdown(p), encoding="utf-8")
    print(f"rendered {out}")
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    root_dir = Path(args.directory)
    packets = sorted(root_dir.rglob("*.json"))
    if not packets:
        print(f"ERROR: no JSON packets found under {root_dir}", file=sys.stderr)
        return 1

    limits: collections.Counter[str] = collections.Counter()
    statuses: collections.Counter[str] = collections.Counter()
    avgs: list[float] = []
    max_single = (0, "")
    over20 = 0
    total_sents = 0
    seen_analogies: collections.Counter[str] = collections.Counter()
    seen_disproofs: collections.Counter[str] = collections.Counter()
    missing_md = 0
    invalid = 0

    for jp in packets:
        if not jp.with_suffix(".md").exists():
            missing_md += 1
        if validate_packet_file(jp, Path.cwd()):
            invalid += 1
        p = json.loads(jp.read_text(encoding="utf-8"))
        limits[p["why_ladder"]["fundamental_limit"]] += 1
        statuses[p["review_status"]] += 1
        mml = normalize_mml(p["mml"])
        l1 = f"{mml['question_and_purpose']} {mml['layer_1_plain_answer']} {mml['answer_changing_condition']}"
        counts = sentence_word_counts(l1)
        if counts:
            avgs.append(sum(counts) / len(counts))
            total_sents += len(counts)
            over20 += sum(1 for c in counts if c > 20)
            if max(counts) > max_single[0]:
                max_single = (max(counts), str(jp))
        seen_analogies[mml["familiar_situation"].strip()[:80]] += 1
        seen_disproofs[p["why_ladder"]["disproof_test"].strip()[:80]] += 1

    dup_a = sum(1 for v in seen_analogies.values() if v > 1)
    dup_d = sum(1 for v in seen_disproofs.values() if v > 1)
    print(f"Audit: {root_dir} ({len(packets)} packets)")
    print(f"  Valid packets:      {len(packets) - invalid}/{len(packets)} (missing .md: {missing_md})")
    print(f"  Review statuses:    {dict(statuses)}")
    print(f"  Fundamental limits: {dict(limits.most_common())}")
    if avgs:
        print(f"  Layer 1 sentences:  mean={sum(avgs)/len(avgs):.1f}w, max={max_single[0]}w ({max_single[1]}), >20w={over20}/{total_sents} ({100*over20/total_sents:.1f}%)")
    print(f"  Duplicate prefixes: analogies={dup_a}, disproof_tests={dup_d}")
    return 1 if (invalid or missing_md) else 0


def cmd_index(args: argparse.Namespace) -> int:
    root_dir = Path(args.directory)
    packets = sorted(root_dir.rglob("*.json"))
    if not packets:
        print(f"ERROR: no JSON packets found under {root_dir}", file=sys.stderr)
        return 1

    groups: dict[str, list[tuple[Path, dict]]] = collections.defaultdict(list)
    limits: collections.Counter[str] = collections.Counter()
    statuses: collections.Counter[str] = collections.Counter()

    for jp in packets:
        p = json.loads(jp.read_text(encoding="utf-8"))
        rel = jp.relative_to(root_dir)
        group = rel.parts[0] if len(rel.parts) > 1 else "flagship"
        groups[group].append((rel, p))
        limits[p["why_ladder"]["fundamental_limit"]] += 1
        statuses[p["review_status"]] += 1

    lines = [
        "# Why-Ladder & MML First-Principles Briefs",
        "",
        f"- **Total briefs:** {len(packets)}",
        f"- **Review status:** " + ", ".join(f"`{k}` ({v})" for k, v in sorted(statuses.items())),
        f"- **Fundamental limits:** " + ", ".join(f"`{k}` ({v})" for k, v in limits.most_common()),
        "",
        "> Draft briefs remain `draft_awaiting_meaning_review` (`claims_allowed: false`) until a human runs `python3 scripts/why_ladder.py review <packet.json> --decision accept`.",
        "",
    ]

    order = ["flagship", "lectures", "deep", "themes", "subthemes", "families", "concepts"]
    ordered_keys = [k for k in order if k in groups] + sorted(k for k in groups if k not in order)
    for g in ordered_keys:
        lines.append(f"## {g.replace('-', ' ').title()} ({len(groups[g])})")
        lines.append("")
        lines.append("| Topic | Brief | Fundamental Limit | Source | Status |")
        lines.append("|---|---|---|---|---|")
        for rel, p in groups[g]:
            md_rel = rel.with_suffix(".md").as_posix()
            title = p["title"].replace("|", "\\|")
            lim = p["why_ladder"]["fundamental_limit"]
            src = p["provenance"]["source"]
            st = p["review_status"]
            lines.append(f"| {title} | [{rel.stem}.md]({md_rel}) | `{lim}` | `{src}` | `{st}` |")
        lines.append("")

    out = Path(args.out) if args.out else root_dir / "INDEX.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    print(f"wrote index {out} ({len(packets)} briefs)")
    return 0


def cmd_review(args: argparse.Namespace) -> int:
    path = Path(args.packet)
    p = json.loads(path.read_text(encoding="utf-8"))
    mapping = {"accept": "accepted", "revise": "revised", "reject": "rejected"}
    p["review_status"] = mapping[args.decision]
    p["claims_allowed"] = args.decision == "accept"
    if args.note:
        p["review_note"] = args.note
    path.write_text(json.dumps(p, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    errs = validate_packet_file(path, Path.cwd())
    if errs:
        print(f"REVIEW SAVED but validation has {len(errs)} errors:", file=sys.stderr)
        for e in errs:
            print(f"  - {e}", file=sys.stderr)
        return 1
    md_path = path.with_suffix(".md")
    md_path.write_text(render_packet_markdown(p), encoding="utf-8")
    print(f"reviewed {path}: review_status={p['review_status']}, claims_allowed={p['claims_allowed']} (re-rendered {md_path})")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description="Why-Ladder + MML packet CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    sc = sub.add_parser("scaffold", help="Create a source-pinned draft packet")
    sc.add_argument("--id", required=True)
    sc.add_argument("--title", required=True)
    sc.add_argument("--source", required=True)
    sc.add_argument("--kind", default="course_concept")
    sc.add_argument("--out", required=True)
    sc.set_defaults(func=cmd_scaffold)

    va = sub.add_parser("validate", help="Validate a single Why-Ladder + MML packet")
    va.add_argument("packet")
    va.set_defaults(func=cmd_validate)

    vall = sub.add_parser("validate-all", help="Recursively validate all packets in a directory")
    vall.add_argument("directory")
    vall.set_defaults(func=cmd_validate_all)

    re_p = sub.add_parser("render", help="Render a validated packet to Markdown")
    re_p.add_argument("packet")
    re_p.add_argument("--out", default=None)
    re_p.set_defaults(func=cmd_render)

    au = sub.add_parser("audit", help="Audit all packets in a directory for quality and diversity")
    au.add_argument("directory")
    au.set_defaults(func=cmd_audit)

    idx = sub.add_parser("index", help="Generate INDEX.md catalog for a directory of briefs")
    idx.add_argument("directory")
    idx.add_argument("--out", default=None)
    idx.set_defaults(func=cmd_index)

    rev = sub.add_parser("review", help="Record a human Meaning Review decision")
    rev.add_argument("packet")
    rev.add_argument("--decision", choices=["accept", "revise", "reject"], required=True)
    rev.add_argument("--note", default="")
    rev.set_defaults(func=cmd_review)
    return ap


def main() -> int:
    ap = build_parser()
    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
