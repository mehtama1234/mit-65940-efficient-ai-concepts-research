# The Closed-Loop AI Systems Operating Platform

> **North star:** Turn a well-framed AI workload and its evidence into the best verifiable system that fits its quality, latency, cost, energy, reliability, privacy, and hardware constraints; observe what that system actually does; then use the result to improve the next decision.

This is the umbrella vision for RooflineOS and Frontier Signal Atlas and their logical planes AtlasOS, FabricOS, and AgentOS. The [RooflineOS + Frontier Signal Atlas control-plane record](rooflineos-frontier-closed-loop-control-plane.md) documents the completed A–D foundation work. Those phases establish capabilities; they do not define the end state.

The Atlas-specific execution sequence is maintained in Frontier Signal Atlas's [North-Star End-to-End Roadmap](https://github.com/mehtama1234/frontier-signal-atlas/blob/main/vision/06-NORTH-STAR-END-TO-END-ROADMAP.md). Use that roadmap for Atlas durability, review-to-PR publication, cross-plane budgets, real measurement, and service hardening; use this document to govern the shared platform outcome and seams.

## The product we are building

An AI systems team should be able to move from **“What should we build or change?”** to a measured, reviewable answer without losing the reasoning, constraints, approvals, or evidence along the way. The platform is a mission-centered operating system for AI work: it helps people discover a system opportunity, choose a solution, execute bounded experiments, operate the resulting system, and learn from its outcomes.

The central object is a **Mission**. A mission states the user problem, task-quality bar, workload shape, target users, latency and throughput objectives, spend or energy budget, privacy and reliability constraints, available models and hardware, and what evidence would disprove the proposed solution. The platform should be able to show a feasible frontier and the tradeoffs behind it, not silently collapse the mission into a single “best” score.

The platform’s unit of value is **verified task outcome under declared resource and operating constraints**. FLOPs, utilization, tokens per second, and model quality are diagnostic measures; none alone defines success. A faster system that fails the task, a cheaper system that violates an SLO, or a research signal without an actionable experiment is not a successful outcome.

## One learning loop, three cooperating planes

```mermaid
flowchart LR
  U[Human goal and constraints] --> A[AtlasOS: evidence, uncertainty, disproof]
  A --> M[Mission contract: outcome, workload, limits]
  M --> G[AgentOS: verified plan and experiment workflow]
  G --> F[FabricOS: model, precision, topology, serving and execution]
  F --> V[Validation: task quality, SLOs, cost, energy, safety]
  V --> D[Deployment and observed operation]
  D --> R[Run evidence and decision receipt]
  R --> A
  R --> M
  H[Human review and policy] -. gates .-> G
  H -. authorizes .-> D
```

The planes are clear product responsibilities, not a requirement to merge the repositories or deploy one monolith:

| Plane | Responsibility | Current product relationship |
|---|---|---|
| **AtlasOS — evidence and decision intelligence** | Collect and pin evidence; preserve source lineage; structure claims, uncertainty, counterevidence, six-limit analysis, disproof tests, signals, reviews, and decision history. | Frontier Signal Atlas owns the research corpus, evidence workflows, and research review decisions. It supplies validated, versioned inputs to missions. |
| **FabricOS — AI system planning and execution** | Map a mission to models, numeric formats, kernels, memory plans, serving policy, topology, training or adaptation plans, and target hardware; validate and operate those plans through explicit adapters. | RooflineOS is the first-principles physics, mission compilation, resource planning, and regime-aware serving control product within this plane. The five product blueprints are workload families served by shared primitives. |
| **AgentOS — verified work orchestration** | Turn a mission into bounded, typed work; execute research, engineering, and experiment steps; check artifacts at every handoff; retry only within budgets; escalate uncertainty or failed gates to people. | Agent workflows coordinate the work across Atlas and Fabric. They do not own or rewrite Atlas decisions or bypass deployment controls. |
| **Signal-Desk Studio — shared experience** | Give researchers, model engineers, and infrastructure operators one way to inspect missions, plans, experiments, evidence, approvals, and outcomes. | A consistent operator experience can span current repository applications without requiring a shared frontend or service boundary on day one. |

## Repository review and product decision

The two repositories already contain the right ingredients for this direction: Atlas preserves research and review state; RooflineOS compiles workload-specific estimates and controls a standalone router; Atlas AgentOS can verify a read-only cross-repository plan handoff. Their current strength is breadth of foundations. Their current weakness is that these foundations do not yet form a measured, authorized operating loop: the flagship path can now import a pinned, operator-supplied task report, but it cannot authenticate the evaluator or target, execute the declared suite against a model, or measure target hardware. Atlas feedback is not yet a complete authenticated review-to-PR cycle, and execution budgets are not shared across provider and deployment boundaries.

The product should therefore deepen one complete, honest journey before adding more dashboards or implying support across every hardware family. The first release path is a reviewed Atlas evidence bundle → explicit serving mission → competing Fabric plans → reproducible configuration → bounded isolated run → task-quality plus target SLO evaluation → append-only decision receipt → human-reviewed Atlas proposal. A stage that lacks a supported adapter ends in a named `unknown` or `hold` state. This keeps the three planes independently evolvable while making their contract transitions testable.

This review also sets a claim boundary for the existing prototypes: plan compilation is not deployment readiness; a successful mock-router check is not task success; parsing an operator-provided Prometheus scrape is not proof that the endpoint is the claimed production target; and a research candidate is not a published Atlas claim. Product breadth becomes support only through a named workload, target, adapter, and acceptance record.

## The end-to-end user journey

1. **Frame the mission.** The user describes the task, workload, expected quality, constraints, target environment, and acceptable risk. Missing or contradictory requirements are made visible.
2. **Ground the decision.** Atlas supplies source-pinned evidence, relevant course and lab results, prior experiments, counterevidence, uncertainty, the binding fundamental limits, and a concrete disproof test. Research drafts remain `claims_allowed: false` until their evidence and human review gates are satisfied.
3. **Explore feasible systems.** Fabric/Roofline compares candidate models and system designs across hardware, precision, memory, serving, training or adaptation, and workload regimes. It preserves Pareto tradeoffs and labels every value as analytical, simulated, in-process, operator-supplied, or independently measured.
4. **Compile a reviewable plan.** The compiler emits versioned recipes, policy, dependencies, evaluation suites, resource bounds, rollout and rollback steps, expected outcomes, and verification gates. Each budget names its resource, unit, scope, provenance, and enforcement point, and distinguishes a planning estimate from a hard execution ceiling. The plan is reproducible and tied to exact inputs and source hashes.
5. **Run verified work.** AgentOS coordinates bounded implementation, experiments, and tests. Every handoff is schema-checked or independently verified. Budgets, retries, timeouts, permissions, and approval points are explicit. Failed checks stop or escalate; they do not turn into success through fluent explanation.
6. **Stage and operate.** Deploy through the matching execution adapter. Start with deterministic simulation or an isolated test target, then read-only observation, then an explicitly approved canary. Production-changing actions are limited by policy, least privilege, rate bounds, audit records, and rollback conditions.
7. **Measure the outcome.** Compare the declared task-quality and operating objectives against real evaluation and telemetry. Keep endpoint timing distinct from GPU timing, and distinguish a measured value from an estimate or a missing value.
8. **Learn and decide.** Record the source and mission versions, plan, approvals, code/configuration digests, test outputs, telemetry provenance, result, counterevidence, and next decision. Reviewed results can update Atlas signals and future mission priors without silently rewriting source evidence.

## Shared platform contracts

These are the seams that make the loop end-to-end. They are logical contracts first; code and storage can remain repository-local until a concrete integration requires a shared service.

- **EvidenceBundle:** immutable source references and hashes, location/page anchors, extraction version, claim status, support and counterevidence, uncertainty, review state, and a disproof test.
- **MissionSpec:** user outcome, workload distribution, model/task context, target hardware, quality floor, SLOs, budget, energy/privacy/safety limits, risk class, and decision owner.
- **PlanBundle:** candidate designs and Pareto tradeoffs, physics assumptions, model/precision/hardware choices, software requirements, expected ranges, validation plan, and deployment/rollback instructions.
- **ExperimentRun:** immutable links to the mission, plan, source revisions, executable/configuration digests, environment, seed or workload, actual observations, test verdicts, and failure modes.
- **DecisionReceipt:** what was proposed, what was measured, which gates passed, what remains unknown, who approved the action, what changed, the rollback trigger, and the next falsifying observation.

Every contract carries stable identifiers and provenance. Hashes prove byte identity, not truth, authority, freshness, or independent verification; each source and measurement must say what was checked. A missing or unavailable value is represented as unavailable, not estimated without a label. Use a common event vocabulary and compatibility rules where needed; do not force one database or one runtime prematurely.

**Current contract milestone:** Atlas defines [`contracts/platform/v1`](https://github.com/mehtama1234/frontier-signal-atlas/tree/main/contracts/platform/v1) as the canonical wire schema, with synthetic examples and validation tests in both Atlas and RooflineOS against the pinned Atlas revision. Atlas exports `EvidenceBundle`; RooflineOS compiles serving `MissionSpec` plus evidence into a `PlanBundle`; AgentOS now persists a bounded read-only `ExecutionPlan`, then records an `ExperimentRun` and conservative `DecisionReceipt`. These six contract types have initial adapters or storage paths, but production-grade durable state, authenticated approvals, authenticated runtime identity, target-backed SLO telemetry, and Atlas review-to-PR feedback remain outstanding. RooflineOS can now execute a bounded text suite through an explicitly allowlisted OpenAI-compatible runtime, but the resulting task score remains `operator_supplied` because evaluator and target identities are not authenticated. This synthetic integration path is not a measured or production end-to-end release.

**Task-evaluation handoff:** `POST /api/v1/mission/contracts/{plan_id}/run-task-evaluation` executes a MissionSpec-pinned JSON suite against an OpenAI-compatible chat target whose exact origin is configured in the task-specific `ROOFLINE_TASK_EVALUATION_ALLOWED_ORIGINS` allowlist. Both task-report write routes fail closed unless `ROOFLINE_TASK_EVALUATION_OPERATOR_TOKEN` (at least 32 characters) and `ROOFLINE_TASK_EVALUATION_OPERATOR_ID` (up to 200 characters) are configured; requests require the matching bearer credential, reject missing or invalid credentials, and the append-only report records the configured principal label. This is a shared service credential, not individual human identity, roles, tenant isolation, or target attestation. The text evaluator uses declared expected substrings, caps suites at 100 cases, requests at 256 output tokens per case, caps each response at 64 KB, and enforces a 55-second total timeout. It records per-case pass/fail, output SHA-256, duration, errors, and a transcript digest; prompts and completion text are not retained in the ledger. RooflineOS derives p50/p95 `evaluator_client_round_trip` from its own wall clock; the scope includes network, server queue/compute, response transit, and JSON parse, and excludes suite scheduling and target-internal TTFT/TPOT. This is measured evaluator-host timing only, not a target SLO. Atlas independently recomputes the percentiles and reclassifies imported timing as `operator_supplied`; TTFT, TPOT, goodput, and hardware metrics stay unavailable. Idempotent retries replay the existing receipt without recontacting the runtime. Target and evaluator identity remain unverified, quality remains `operator_supplied`, and the result stays on hold. The cross-repo smoke asserts anonymous execution is rejected, then uses a local synthetic OpenAI-compatible test double; it is not model or production identity evidence.

**Adapter progress:** Atlas now has a read-only theme-to-`EvidenceBundle` endpoint. It hashes the exact MML file bytes it reads, validates the output against the shared schema, refuses missing or invalid source packets, and exports claims as drafts unless a persisted human `accept` review is present for the same packet content. The current database does not retain each packet's ingest commit, so the adapter emits `revision_kind: "unknown"` and a SHA-256 content pin. This proves byte identity, not repository history; durable ingest revision capture remains required before this can claim commit-level provenance.

RooflineOS's `/api/v1/mission/compile-contract` endpoint accepts versioned serving missions and source-pinned evidence, requires explicit task-quality, TTFT, and TPOT constraints plus a task-evaluation reference, suite SHA-256, and expected case count, and produces multiple compiler candidates under the documented `rooflineos.serving.v1` profile. All plan metrics are labeled simulated, the selected candidate remains unset, and `approval_required` is true. EvidenceBundle, MissionSpec, PlanBundle, ExperimentRun, and DecisionReceipt records are appended to SQLite with canonical content digests and parent links; API history retrieval is read-only, and SQLite triggers reject record updates or deletes. Plan identity includes canonical MissionSpec and EvidenceBundle digests plus the producer revision when the worktree is clean; dirty worktrees emit an unknown revision. The in-process verifier has a fixed 10-second budget, requires an idempotency key, records failed attempts, replays the same result for repeated keys, and treats a new key as a new attempt. Its mock-router observations are labeled `in_process`; task quality, model TTFT/TPOT, and target hardware telemetry are explicitly stored as unavailable. It evaluates a local mock router only. An operator can import bounded per-case results for the declared suite and candidate; RooflineOS requires the report count to match the declared suite count, recomputes the pass ratio, pins the complete report in an immutable `ExperimentRun`, and stores it as `operator_supplied`. The target and evaluator identity remain unverified, and every imported report yields a `hold` receipt with `claims_allowed: false` and execution disabled. See the [task-evaluation import acceptance record](acceptance/2026-12-04-task-evaluation-import-acceptance.md). The suite is not executed by this adapter, and no target SLO or hardware performance is measured.

Atlas AgentOS now accepts these contracts in its `roofline-plan-review` DAG and appends a content-hashed `ExecutionPlan`, `ExperimentRun`, and `DecisionReceipt` for each validated run. The ExecutionPlan states the local workflow's actual hard ceilings, their enforcement scope, and workflow-policy provenance. Separate local verifier nodes validate schemas, recompute MissionSpec and EvidenceBundle digests, check candidate bounds, and enforce the simulated/unselected/approval-required policy. Its run record is capped at 1 MiB of input, five verifier steps, ten seconds per advance, zero provider calls, and zero external writes. These workflow limits apply to local plan review; they are not a model-serving or provider-spend budget. In particular, a Fabric rollout-throughput estimate cannot be treated as an external model token ceiling unless a versioned, workload-matched mapping defines and verifies that conversion. The final artifact remains `verifiers_passed_pending_human_decision`; this does not authenticate the reviewer, promote Atlas claims, or authorize deployment. Hard Fabric budget enforcement through ModelRouter and a durable cross-repo AgentOS-to-Roofline run identity remain future work.

`platform/e2e/verify_cross_repo_plan_review.py` runs Atlas, RooflineOS, and a local synthetic OpenAI-compatible target as separate HTTP services with temporary databases. It obtains a source-hashed Atlas bundle, compiles a RooflineOS PlanBundle, executes ten mission-pinned synthetic cases against the target, submits the resulting report to Atlas AgentOS, and replays the verifier run. Nine of ten synthetic cases pass. The journey verifies actual contract and evaluator wiring, not real model execution or target performance; the final state remains pending human decision with claims and execution disabled. See the [bounded task-evaluator acceptance record](acceptance/2026-12-04-bounded-task-evaluator-acceptance.md).

The [2026-12-04 clean-checkout acceptance snapshot](acceptance/2026-12-04-platform-acceptance.md) records an earlier exact revision pair. The [bounded Prometheus acceptance update](acceptance/2026-12-04-bounded-prometheus-acceptance.md) records the first later RooflineOS revision. The [router-fleet boundary acceptance update](acceptance/2026-12-04-router-fleet-boundary-acceptance.md) records the exact fleet allowlist revision and completed CI. The [Atlas publisher-loop acceptance update](acceptance/2026-12-04-atlas-publisher-loop-acceptance.md) records a fresh-checkout publisher and cross-repo verification pair, with exact CI status. Treat each snapshot as revision-scoped evidence; refresh it when either contract implementation or integration pin changes.

Serving simulations and router-fleet operations now require signed operator scopes and private tenant-owned ledger records. Fleet status checks remain bounded to the configured target-origin allowlist; the local proxy benchmark remains synthetic. Fleet policy application is held until the control plane can authenticate approvals, verify a canary, and roll back. Direct router policy hot reload now requires a bearer token configured through `ROOFLINE_ADMIN_TOKEN`; when the secret is absent, the write endpoint is disabled. This is an explicit support boundary, not a completed production approval system.

## The five system families share the same mission engine

The current product blueprints are not five disconnected dashboards or a promise to implement every algorithm at once. They are mission families that reuse evidence, constraints, model/hardware descriptions, planning, evaluation, receipts, and governance:

1. **Regime-aware inference and agent serving:** meet task-quality and TTFT/TPOT/goodput objectives across changing load, cache, and hardware regimes; safely compare and control routers, prefill/decode pools, speculation, and KV strategies.
2. **Precision and model compilation:** inspect supported model weights and activations, select quantization or kernel paths, then gate them on task-level quality and target-hardware performance.
3. **Edge and robotics:** map model/control tasks to Flash, SRAM, latency, power, sensor, and safety envelopes; validate target-specific execution before field use.
4. **Visual and video systems:** jointly plan compression, attention, resolution, temporal quality, memory, latency, and accelerator limits, with repeatable human or task-based quality evaluation.
5. **Training, adaptation, and clusters:** plan topology, parallelism, memory, data, adaptation and alignment runs; measure task utility and systems cost, and stop when independent evaluation or safety gates fail.

Shared primitives should make a new family a new set of adapters, constraints, and verifiers—not a second platform.

### Verified implementation boundary

The code and tests below establish deterministic software behavior for these paths. They do not establish production support, hardware speedups, or task quality. Upgrade a row only after the named workload runs on an identified target and its task and operating SLOs are independently evaluated.

| Family | Verified implementation today | Evidence and current boundary |
|---|---|---|
| Regime-aware serving | Mission compilation emits simulated alternatives; the bounded verifier exercises an in-process mock router; a suite runner executes pinned text cases only against an explicitly allowlisted OpenAI-compatible origin; operator reports can still be imported separately. Calibration imports calculate from submitted Prometheus or JSONL bytes. | `platform/backend/app/routers/mission.py`; `platform/backend/app/services/task_evaluator.py`; `platform/backend/tests/test_mission_compiler.py`; `platform/backend/tests/test_task_evaluator.py`; `platform/backend/tests/test_calibration.py`. The suite runner records pass/fail, output hashes, and per-case duration, but result evidence remains `operator_supplied` pending independent evaluator and target authentication. TTFT, TPOT, goodput, and target hardware telemetry remain unavailable. The repository E2E target is synthetic; no real model or hardware SLO is claimed. |
| Precision and model compilation | Physics recipes and synthetic tensor profiles run locally; bounded Safetensors uploads produce tensor statistics and calibration candidates. | `platform/backend/app/routers/quant.py`; `platform/backend/tests/test_physics_invariants.py`; `platform/backend/tests/test_uploaded_tensor_profiler.py`. No quantized model is executed, and no task-retention or target-kernel result is claimed. |
| Edge and robotics | A deterministic solver estimates memory and latency under declared device limits. | `platform/backend/app/routers/edge.py`; `platform/backend/tests/test_physics_invariants.py`. No target device, sensor loop, energy draw, or field safety behavior is measured. |
| Visual and video | A deterministic planner estimates compression, attention, memory, and generation-work tradeoffs. | `platform/backend/app/routers/visual.py`; `platform/backend/tests/test_v2_upgrades.py`. It does not render an image or video, and has no human visual or temporal-quality evaluation. |
| Training, adaptation, and clusters | A deterministic planner estimates topology, parallelism, memory, and pipeline tradeoffs. | `platform/backend/app/routers/cluster.py`; `platform/backend/tests/test_physics_invariants.py`. It does not launch distributed training, measure MFU, or validate adaptation quality. |

The task-evaluation HTTP client disables environment-derived proxy settings (`HTTP_PROXY` / `HTTPS_PROXY`) in addition to enforcing its exact-origin allowlist and refusing redirects. This closes ambient proxy routing for that adapter only; it is not global network isolation, and the target, model, and hardware remain unverified.

These capability paths provide planning, local verification, bounded task execution on an allowlisted runtime, evidence intake, and tenant-scoped history for RooflineOS quantization recipes, edge builds, and pretraining plans. Those reads use explicit `quant:read`, `edge:read`, and `cluster:read` scopes and hide legacy rows without complete ownership attribution. The next support upgrade is authenticated evaluator and target identity, raw output retention or independently retrievable output artifacts, and workload-matched target SLO collection. After that, validate supported deployment adapters and separately approved canary controls.

The live Prometheus adapter preserves partial scrapes as partial evidence: absent values remain unavailable, and it withholds a regime recommendation until the scrape includes both concurrency and prompt length. The `live_prometheus` label identifies the input source; metric-level availability identifies what the source actually supplied.

The live Prometheus connector now limits requests to an operator-configured exact origin, the `/metrics` path, no redirects, and a 1 MB response ceiling. Router-fleet status polling has a separate exact-origin allowlist, defaults to loopback on port 8080, and does not follow redirects; the local observability profile restricts it to the internal router service. These are adapter-level boundaries, not global network isolation, authentication, or production authorization. Other outbound integrations still need their own explicit target policies and security review before they are treated as approved operating paths.

## Autonomy and evidence boundaries

The platform earns autonomy incrementally. Each adapter and mission declares its operating level:

| Level | Allowed behavior |
|---|---|
| 0 — Explain | Read pinned evidence and produce a traceable recommendation. |
| 1 — Simulate | Run deterministic models and clearly labeled synthetic or analytical evaluations. |
| 2 — Experiment | Execute bounded jobs in a sandbox or explicitly selected test environment. |
| 3 — Observe | Read production telemetry and compare it with declared objectives. |
| 4 — Act under policy | Apply a limited change only after required approval, with scoped credentials, rate limits, audit receipt, canary, and tested rollback. |

An integration does not inherit a higher level just because another integration has it. The default is no production write authority. Human approval remains mandatory for research-claim acceptance, high-impact policy changes, unsafe or irreversible experiments, and any action whose evidence or rollback path is inadequate.

The cross-plane identity target is specified in the [platform authorization boundary](platform-authorization-boundary.md). RooflineOS task-evaluation writes and Atlas AgentOS run and extraction DecisionRun lifecycles now use signed, scoped principals with tenant filtering in those bounded record families. This does not yet protect all Atlas or RooflineOS durable data, verify human or target identity, rotate signing keys, or provide application-to-application token delegation.

Maintain the evidence contracts already established in these repositories: six fundamental-limit categories; a complete Why-Ladder and falsifiable disproof test for research claims; source hashes and review state; `claims_allowed: false` for drafts; explicit telemetry modes; zero external CDN assets; local, deterministic tests; and audit records for failed as well as successful actions. A simulator must never be presented as measured hardware or production evidence.

## What “end to end” means at completion

The goal is achieved when a qualified user can complete and audit all of these journeys through supported integrations:

1. **Evidence to useful system:** choose a reviewed, source-pinned opportunity; create a mission; compare at least two feasible system designs; compile one reproducibly; run its verification suite; and obtain a decision receipt that explains the result and remaining uncertainty.
2. **Workload to guarded operation:** import or capture a real workload; characterize it with correctly scoped metrics; plan and test a serving or training configuration; stage it; observe it against task and operational SLOs; and, when authorized, apply or roll back a bounded change with complete audit history.
3. **Failure to learning:** detect a failed task, SLO, resource bound, or verifier; preserve the failing evidence; diagnose the relevant system constraints; propose a minimal countermeasure and disproof test; get the right approval; then feed the measured result back to the mission and reviewed evidence record.

For the five system families, the platform exposes a usable mission path with family-specific constraints, verifiers, and evaluation. Claim production support only for hardware and integrations actually exercised in the acceptance matrix. Full production control is not implied by a passing local prototype.

Completion also requires production-grade foundations appropriate to the enabled autonomy level: identity and role enforcement, tenant and secret isolation, bounded network access, signed/versioned plans, data retention and deletion rules, resilient persistence and backup/restore, audit export, monitoring of the platform itself, incident and rollback procedures, and independent security review of write-capable adapters. Any inaccessible infrastructure or partner integration is a named acceptance boundary, not a simulated pass.

## How to build toward it

The previous **Phases A–D** delivered key foundation capabilities: bounded remote-router inspection, token-gated router policy hot reload, OpenAI-compatible load measurement, durable receipts, telemetry calibration, weight inspection, cross-domain synthesis, and provisioned observability with regression coverage. Treat these as a capability baseline, not as completion of this platform vision.

Continue with outcome-based workstreams, sequenced by evidence and dependencies:

1. **Unify the mission language.** Maintain the shared EvidenceBundle, MissionSpec, PlanBundle, ExecutionPlan, ExperimentRun, and DecisionReceipt contracts. Map current Atlas, RooflineOS, router, and AgentOS artifacts to them. Prove a read-only cross-repository journey before consolidating services.
2. **Close the flagship serving loop.** Complete an evidence-to-mission-to-plan-to-test-to-stage-to-measure-to-receipt path on a named supported serving backend. Add real load and telemetry only where available; preserve unavailable metrics and define success against a declared workload and task.
3. **Add bounded verified workflows.** Let AgentOS coordinate artifact preparation, tests, evaluations, and reviews across both repositories, with durable state, typed gates, human escalation, budgets, and reproducible reruns.
4. **Generalize the system engine.** Bring model precision, edge/robotics, visual/video, and training/adaptation plans onto the same mission, evaluation, and receipt contracts. Validate each against its own hardware and task boundary.
5. **Earn safe autonomy and operability.** Add identity, authorization, sandboxing, secret management, risk-tiered approvals, canaries, rollback, audit export, service-level monitoring, restore drills, and deployment controls before enabling write actions for additional environments.
6. **Continuously falsify and improve.** Maintain independent task and performance suites, scenario coverage, regression baselines, drift detection, evidence freshness, and periodic red-team tests. Promote a recommendation only when the stated acceptance gates and disproof tests pass.

**Current acceptance checkpoint (2026-12-04):** RooflineOS versioned contract records are tenant-owned, with `mission:compile`, `mission:verify`, and `mission:read` scopes in addition to signed task-evaluation operations. RooflineOS now supports manually configured overlapping RS256 key sets selected by JWT `kid`; it does not yet fetch JWKS or automate key rollover. Atlas AgentOS `DepartmentRun` and extraction `DecisionRun` records are tenant-filtered with distinct run/read/review/observe permissions. AgentOS gate approval and Atlas extraction decision review reject the run creator's signed subject; missing creator identity fails closed for migrated extraction runs. A different same-tenant reviewer may read a completed blind-session receipt but cannot resume or submit judgments. These signed subjects do not verify distinct people. Legacy unowned contract rows remain hidden. Operator-supplied telemetry calibration has tenant-owned writes and filtered ledger/export/Prometheus reads; older unowned calibration rows stay hidden. Quantization recipe, edge build, and cluster pretraining history also has bounded tenant reads, while unattributed legacy rows remain hidden. Non-local/test profiles fail closed, with an explicit local-only fixture for browser and monitoring demos. The fresh cross-repository journey uses separate scoped tokens and still produces a hold receipt. Remaining gates include Atlas claim/review/watchlist records, other non-contract legacy operational records, identity-bearing application-to-application calls and automated key discovery/rotation, verified human identity, target identity, and production readiness. See [the authorization boundary and acceptance gates](platform-authorization-boundary.md), [planner history tenant-read acceptance](acceptance/2026-12-04-rooflineos-planner-history-tenant-read.md), and [the paired Atlas review separation evidence](https://github.com/mehtama1234/frontier-signal-atlas/blob/codex/agentos-fail-fast-plan-verifiers/vision/acceptance/2026-12-04-extraction-review-separation.md).

The [extraction DecisionRun tenant-isolation acceptance record](acceptance/2026-12-04-extraction-decision-tenant-isolation.md) captures the latest exact paired revisions and fresh-checkout evidence.

The [RooflineOS contract-ledger tenant-isolation acceptance record](acceptance/2026-12-04-rooflineos-contract-tenant-isolation.md) captures the current mission/plan/run/receipt boundary and cross-tenant verification.

The [RooflineOS signing-key overlap acceptance record](acceptance/2026-12-04-rooflineos-auth-key-overlap.md) documents explicit multi-key verification and its limits.

The [RooflineOS telemetry calibration isolation acceptance record](acceptance/2026-12-04-rooflineos-calibration-tenant-boundary.md) documents tenant-scoped imports and read/export paths. The [planner history tenant-read acceptance record](acceptance/2026-12-04-rooflineos-planner-history-tenant-read.md) closes tenant-scoped read access for quantization, edge, and pretraining planner records.

The [current cross-repository plan-review smoke](acceptance/2026-12-04-cross-repo-smoke-current-pair.md) refreshes the paired checkout proof: pinned Atlas evidence, five simulated RooflineOS candidates, ten synthetic task cases, seven Atlas AgentOS verifiers, and replay all produced a hold receipt with claims and execution disabled. The target identity was unverified, so this is integration evidence rather than measured serving quality.

At every step, prefer a small, complete, independently verifiable user journey over a broad surface of disconnected features. The north star is the learning loop; the current implementation plan is subordinate to it and should change when new evidence changes the best path.
