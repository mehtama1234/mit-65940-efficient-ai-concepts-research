# Codex Build Handoff — RooflineOS Full-Stack Platform

> **Mission for Codex:** Build the full-stack **RooflineOS** application (`platform/backend/` + `platform/frontend/`) directly inside this repository, grounded 100% in the verified physics equations in `labs/lab01`–`lab11`, the paper registry in `papers/paper-registry.json`, and the specifications in `vision/architecture/01-system-architecture.md`, `02-backend-spec.md`, and `03-frontend-spec.md`.

---

## 1. Ground-Truth Files to Read First (Do Not Guess)

Before writing any code, inspect these files in this repository:
1. `vision/platform-north-star.md` & `vision/products/01-*.md`..`05-*.md` (product wedges & kill criteria)
2. `vision/architecture/01-system-architecture.md` (overall topology & dual-mode design)
3. `vision/architecture/02-backend-spec.md` (exact FastAPI endpoints, Pydantic v2 schemas, hysteresis rules, DB schema)
4. `vision/architecture/03-frontend-spec.md` (exact React/TS component tree, 6 workspaces, SVG visualizations)
5. `labs/lab01_roofline_io_aware_gpu_execution.py` .. `labs/lab11_distributed_training_and_zero_fsdp.py` (authoritative deterministic physics equations)
6. `papers/paper-registry.json` & `mml/*.json` (authoritative paper & plain-language provenance data)

---

## 2. Phased Implementation Plan (Build & Verify Sequentially)

### Phase 1 — Backend Physics Kernel & FastAPI Service (`platform/backend/`)
1. Initialize `platform/backend/pyproject.toml` (Python 3.12, `fastapi`, `uvicorn`, `pydantic>=2`, `pytest`, `httpx`).
2. Implement `app/physics/` modules (`roofline.py`, `compression.py`, `edge.py`, `serving.py`, `cluster.py`) by parameterizing the exact verified formulas from `labs/lab01`–`lab11`.
3. Implement `app/services/regime_controller.py` with:
   - Deterministic 24-hour diurnal traffic generator (quiet morning low-batch → midday high-concurrency chat → evening long-context coding agents).
   - Hysteresis state machine enforcing: speculation OFF at `concurrency >= 24`, ON at `concurrency <= 18`; PD rebalance dwell time `>= 30s`; KV-migration circuit breaker at `> 15 ms`.
4. Implement all 5 routers (`/api/v1/serving/*` including SSE `/stream`, `/api/v1/quant/compile`, `/api/v1/edge/synthesize`, `/api/v1/cluster/plan`, `/api/v1/knowledge/graph`) + SQLite persistence (`app/db.py`).
5. **Phase 1 Gate:** Run `pytest -v` in `platform/backend/` — **100% pass** including all physics invariants in Section 3 below.

### Phase 2 — Frontend 6-Workspace Studio (`platform/frontend/`)
1. Scaffold Vite + React 18 + TypeScript (strict) + Tailwind CSS in `platform/frontend/` with Vite proxy `/api` → `http://localhost:8000`.
2. Build shared components: `ProvenanceBar.tsx` (mode badge + governing equation + kill criterion), `RooflineChart.tsx` (log-log SVG), `KvBlockHeatmap.tsx`, `SramWaterfall.tsx`, `OutlierHistogram.tsx`, `ClusterTopology.tsx`.
3. Build all 6 workspaces (`MissionControl`, `ElasticServe`, `BitSmith`, `TinyForge`, `ClusterCoPilot`, `KnowledgeGraph`) wired live to the FastAPI backend (zero mocked/hardcoded frontend math!).
4. Add light/dark theme toggle persisted in `localStorage` and responsive desktop (`1280×800`) + mobile (`390×844`) layouts.
5. **Phase 2 Gate:** Run `npm run typecheck && npm run build` — **0 TypeScript errors, 0 build errors, 0 external CDN requests**.

### Phase 3 — Integration, Dev Launcher & End-to-End Verification
1. Add a single-command dev script `platform/dev.sh` (starts FastAPI on `:8000` and Vite on `:5173`) and `platform/README.md`.
2. Add a Playwright E2E test `platform/e2e/verify_app.py` that boots both servers, visits all 6 workspaces in headless Chromium at `1280×800` and `390×844` (light & dark themes), verifies:
   - Live SSE ticks arrive in `ElasticServe` and policy switches occur cleanly.
   - Toggling `MCUNetV2 Patch Inference` in `TinyForge` flips peak SRAM from `> 256 KB` (red) to `<= 256 KB` (green).
   - `0` console errors, `0` failed network requests, `0` horizontal overflows.
3. Ensure existing repo gates still pass: `python3 labs/run_all_labs.py && python3 scripts/verify_site.py`.

---

## 3. Non-Negotiable Physics & Correctness Invariants (Must Be Unit-Tested)

Codex MUST include automated `pytest` assertions verifying:
1. **Roofline Decode Wall:** H100 FP16 `B=1, H=4096` decode utilization `< 1.0%` (`~0.34%`); `B=512` prefill `>= 90%`; FlashAttention seq=4096 HBM traffic reduction `>= 15×`.
2. **Sparsity Reality:** 50% unstructured CSR memory footprint `>` dense FP16 (`48 MB > 32 MB`), while 2:4 structured `<` dense (`18 MB`) and speedup `> 1.5×`.
3. **Outlier Quantization:** Under 50× activation outliers, SmoothQuant INT4 MSE reduction `>= 10×` over naive per-tensor INT4; per-group G=16 MSE `<` per-tensor MSE.
4. **Regime Controller Safety:** Speculation automatically turns OFF when `concurrency >= 24` (preventing the high-batch `0.5×` regression) and does NOT oscillate within the deadband `[19, 23]`.
5. **TinyML SRAM Wall:** Full-frame 112×112 early stage exceeds `256 KB` SRAM (`FITS_SRAM == False`), while MCUNetV2 4×4 patch slicing drops peak SRAM `<= 256 KB` (`FITS_SRAM == True`).
6. **QLoRA & Distributed Bounds:** 32B QLoRA fits inside `48 GB` (`< 25 GB` state); 70B ZeRO-3 across 64 GPUs `< 20 GB/GPU`; `p=8, m=48` pipeline bubble `< 15%`.

---

## 4. Strict Guardrails (Do Not Violate)

* **Zero Fake Frontend Numbers:** Every metric shown in React MUST come from `/api/v1/*` backed by `app/physics/`.
* **Zero External CDNs:** No Google Fonts CDN, no unpkg/cdnjs scripts; bundle all CSS/JS locally.
* **Zero Marketing Clichés:** Never use *revolutionary, paradigm shift, state-of-the-art, holistic, unlocks, seamless, game-changer, synergy* in UI copy.
* **Do Not Break Existing Repo Files:** Keep `raw-material/`, `analysis/`, `research/`, `mml/`, `labs/`, `papers/`, `site/` intact and passing their existing CI checks.
