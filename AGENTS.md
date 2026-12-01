# Agent Working Standard: Plain-Language & First-Principles Research (MML)

All research notes, concept packets, and study briefs in this repository MUST follow the **Plain-Language & First-Principles Standard** (Research-Signals provenance + 5-Rung Why-Ladder + Mental-Model-Lab 3-Layer contract).

## 1. Evidence Pinning First
- Never rewrite, summarize, or claim results without pinning the exact `source` path or URL, its SHA-256 hash (`sha256`), and the honest `inspection_scope` (`complete_source_read` or `selected_sections_read`).
- Never invent numbers, titles, or claims not supported by the inspected source.
- Keep `review_status: "draft_awaiting_meaning_review"` and `claims_allowed: false` on every draft packet until a human completes Meaning Review (`Accept / Revise / Reject`).

## 2. The 5-Rung Why-Ladder (No Fake "Why" Answers)
Every packet must climb all 5 rungs until it bottoms out in one of the **6 fundamental limits**:
`information`, `waiting_or_movement`, `feedback_or_delay`, `sample_support`, `boundary_constraint`, or `incentive_or_proxy_gap`.

1. **`what_changed`** — The exact method, representation, or design change introduced in the source.
2. **`why_it_helps`** — The immediate causal mechanism. **Never** use circular result-words (*"more robust"*, *"more efficient"*, *"works better"*, *"better performance"*, *"higher accuracy"*, *"more scalable"*).
3. **`why_that_matters` + `fundamental_limit`** — Which of the 6 fundamental limits it removes or tightens.
4. **`simple_picture`** — A concrete everyday physical or human picture anyone can visualize.
5. **`disproof_test`** — The exact test or condition that would prove the explanation wrong.

## 3. MML 3-Layer Plain Language (Everyday Words First)
- **Layer 1 (`question_and_purpose`, `everyday_words`, `layer_1_plain_answer`, `answer_changing_condition`):**
  - Open with an everyday puzzle and answer it using **4–6 declared ordinary words** (`everyday_words`).
  - State the **answer-changing condition**.
  - **Zero** unanchored technical jargon and **zero** marketing clichés (*revolutionary, paradigm shift, state-of-the-art, holistic, unlocks, seamless, game-changer, synergy*).
  - Keep average sentence length `<= 26` words and max single sentence length `<= 35` words.
- **Layer 2 (`familiar_situation`, `what_analogy_does_not_preserve`, `transfer`, `rubric`):**
  - Give a recognizable analogy AND explicitly name **`what_analogy_does_not_preserve`**.
  - Include one unfamiliar transfer puzzle (same mechanism, different surface setting) with `strong`, `partial`, and `misconception` rubric anchors.
- **Layer 3 (`precise_terms`, `evidence`):**
  - Only *after* the everyday meaning is clear, attach formal technical terms anchored to their plain meanings, plus `source_spans`, `evidence_boundaries`, and any deterministic verification script.

## 4. Repeatable CLI Workflow
```bash
# 1. Scaffold a source-pinned draft packet
python3 scripts/why_ladder.py scaffold \
  --id "course_concept:<slug>" \
  --title "<Topic Title>" \
  --source "<path/to/source>" \
  --kind course_concept \
  --out analysis/why-ladder/<slug>.json

# 2. Read the actual source and fill all 5 Why-Ladder rungs + 3 MML layers

# 3. Validate until exit 0 (single or batch)
python3 scripts/why_ladder.py validate analysis/why-ladder/<slug>.json
python3 scripts/why_ladder.py validate-all analysis/why-ladder

# 4. Render Markdown brief, audit quality, and refresh INDEX.md
python3 scripts/why_ladder.py render analysis/why-ladder/<slug>.json --out analysis/why-ladder/<slug>.md
python3 scripts/why_ladder.py audit analysis/why-ladder
python3 scripts/why_ladder.py index analysis/why-ladder

# 5. Human Meaning Review (sets claims_allowed=true only on accept)
python3 scripts/why_ladder.py review analysis/why-ladder/<slug>.json --decision accept --note "Verified"
```

---

## Signal-Desk OS — Thin Reusable Fleet Loop

This repository is wired to the canonical Signal-Desk Engine (`mehtama1234/frontier-signal-atlas/.github/workflows/reusable-signal-desk.yml@main`) via `signal-desk.json` and `.github/workflows/signal-desk.yml`.

To process the next bounded wave (4 topics) from `data/exports/BACKFILL-QUEUE.md`:
1. Write evidence-pinned `research/deep-surveys/<slug>.md` citing only verified local files.
2. Scaffold, fill, validate (`exit 0`, `draft_awaiting_meaning_review`, `claims_allowed: false`), and render `mml/<slug>.json` + `mml/<slug>.md`.
3. Add deterministic Zero-GPU lab `labs/labNN_<slug>.py` (`simulate() -> dict`) and run `python3 labs/run_all_labs.py`.
4. Run `build_repo_pack.py --target .` and `sync_drive_subfolder.py --target .` (from `frontier-signal-atlas/engine/` or the global `signal-desk-ops` skill) to sync native Google Docs into `Signal-Desk-NotebookLM/<repo>/`.
