# MIT 6.5940 (Fall 2026) — TinyML & Efficient AI Computing Concepts Research

Source-pinned first-principles research workspace for **MIT 6.5940: TinyML and Efficient AI Computing (Fall 2026)** by Prof. Song Han & Shang Yang ([course page](https://hanlab.mit.edu/courses/2026-fall-65940), [Fall 2026 YouTube playlist](https://www.youtube.com/playlist?list=PLH7PIPKvCm38)).

Follows the **Plain-Language & First-Principles Standard** (`AGENTS.md`): SHA-256 evidence pinning, 5-Rung Why-Ladder down to the 6 fundamental limits, and 3-Layer Mental-Model-Lab (MML) plain-language contract.

## Repository Layout

- `raw-material/slides/text/lec-01.txt` .. `lec-19.txt`: Extracted text from all 19 official Fall 2026 slide PDFs with SHA-256 hashes.
- `raw-material/youtube/`: Fall 2026 YouTube transcripts, metadata, and `raw-material/source-manifest.json`.
- `raw-material/labs/`: Lab 1 (`lab1_gpu_basics_README.md`) and `labs-manifest.json` (Labs 0–5 + Project Ideas).
- `analysis/themes/`: Verified **5 Themes** (`theme-map.json`) and **15 Subthemes** (`subtheme-map.json`).
- `analysis/lectures/`: 19 source-pinned per-lecture briefs (`lec-01.md` .. `lec-19.md`).
- `analysis/why-ladder/`: **15 validated 5-Rung Why-Ladder + 3-Layer MML packets** (`*.json`, `*.md`, `INDEX.md`).
- `analysis/concepts/concept-atlas.json` & `analysis/throughlines/big-picture-map.md`: Unified course concept graph.
- `experiments/run_all.py`: 5 deterministic zero-GPU verification labs (Roofline, Outlier Quantization, KV-Cache Paging, 2:4 Sparsity, Pipeline Parallelism).
- `site/`: Local-only Signal Desk editorial reader (`index.html`, `themes.html`, `lectures.html`, `concepts.html`, `labs.html`).

## Validation & Build Commands

```bash
python3 experiments/run_all.py
python3 scripts/why_ladder.py validate-all analysis/why-ladder
python3 scripts/why_ladder.py audit analysis/why-ladder
python3 scripts/why_ladder.py index analysis/why-ladder
python3 scripts/build_site.py
python3 scripts/verify_site.py
```
