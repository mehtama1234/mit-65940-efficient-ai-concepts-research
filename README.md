# MIT 6.5940 (Fall 2026) — TinyML & Efficient AI Computing Concepts Research

Source-pinned first-principles research workspace for **MIT 6.5940: TinyML and Efficient AI Computing (Fall 2026)** by Prof. Song Han & Shang Yang ([course page](https://hanlab.mit.edu/courses/2026-fall-65940), [Fall 2026 YouTube playlist](https://www.youtube.com/playlist?list=PLH7PIPKvCm38)).

Follows the **Plain-Language & First-Principles Standard** (`AGENTS.md`): SHA-256 evidence pinning, 5-Rung Why-Ladder down to the 6 fundamental limits, and 3-Layer Mental-Model-Lab (MML) plain-language contract.

## Repository Layout

- `raw-material/slides/text/lec-01.txt` .. `lec-19.txt`: Extracted text from all 19 official Fall 2026 slide PDFs with SHA-256 hashes.
- `raw-material/youtube/`: Fall 2026 YouTube transcripts, metadata, and `raw-material/source-manifest.json`.
- `raw-material/labs/`: Lab 1 (`lab1_gpu_basics_README.md`) and `labs-manifest.json` (Labs 0–5 + Project Ideas).
- `analysis/themes/`: Verified **5 Themes** (`theme-map.json`) and **15 Subthemes** (`subtheme-map.json`).
- `analysis/survey/sota-2026-efficient-ai-first-principles.md`: **20-Subtheme Late-2026 First-Principles Frontier Atlas** integrating all 12 verified Zero-GPU labs with **76 SHA-256-pinned LinkedIn posts** (`raw-material/uploaded/linkedin/index.json`, 69 resolved shortlinks, 44 primary anchors) and **3 Nov–Dec 2026 frontier briefs** (`raw-material/frontier-sources/index.json`: Native W4A4 NVFP4 vs. W4A16, FlipQuant `arXiv:2611.18769`, RaZeR, FastGen-Causal PDD `arXiv:2612.27215`).
- `analysis/lectures/`: 19 source-pinned per-lecture briefs (`lec-01.md` .. `lec-19.md`).
- `analysis/why-ladder/`: **15 validated 5-Rung Why-Ladder + 3-Layer MML packets** (`*.json`, `*.md`, `INDEX.md`).
- `research/deep-surveys/`, `mml/`, `labs/`: **11 PhD-depth equation dossiers**, **11 canonical Signal-Desk MML packets**, **11 deterministic Zero-GPU verification labs** (`labs/run_all_labs.py`), and **33 NotebookLM podcast kit files** (`data/exports/notebooklm/`).
- `papers/`: **Papers & Findings Atlas** (`paper-registry.json`, `findings-matrix.md`, and 21 individual paper cards in `papers/cards/`).
- `vision/`: **Platform Visionary & Product North Stars** (`platform-north-star.md`, 5 product blueprints in `vision/products/`, and `roadmap-and-bets.md`).
- `analysis/concepts/concept-atlas.json` & `analysis/throughlines/big-picture-map.md`: Unified course concept graph.
- `experiments/run_all.py`: 5 deterministic zero-GPU verification labs for the editorial reader.
- `site/`: Local-only Signal Desk editorial reader (`index.html`, `themes.html`, `lectures.html`, `concepts.html`, `papers.html`, `vision.html`, `labs.html`, `learn.html`).

## Validation & Build Commands

```bash
python3 experiments/run_all.py
python3 scripts/why_ladder.py validate-all analysis/why-ladder
python3 scripts/why_ladder.py audit analysis/why-ladder
python3 scripts/why_ladder.py index analysis/why-ladder
python3 scripts/build_site.py
python3 scripts/verify_site.py
```

## Website

`site/index.html` is the course's start page, built from the signal-desk-ui kit: one page for each unit, a sources page
with every number, its source and where in it, and the kit's own CSS, one script and fonts in `site/sd-kit/`. It makes
no network request. The older pages stay in `site/`; the start page lists `earlier-index.html` and the pages its menu links to under "Earlier notes".

To rebuild it, with a signal-desk-ui checkout beside this one (run `npm ci` there once):

```bash
scripts/build_site_from_kit.sh ../signal-desk-ui
```

Open `site/index.html` in a browser; the folder also works from any static host. `site/site.json` records the kit
commit and the export date.
