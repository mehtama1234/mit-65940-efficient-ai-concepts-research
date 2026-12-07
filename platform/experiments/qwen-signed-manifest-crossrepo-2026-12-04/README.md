# Local Qwen signed-manifest journey — 2026-12-04

## Result

The paired RooflineOS and AtlasOS journey now evaluates the real cached Qwen2.5 1.5B Q4_0 model through a local CPU runtime. The target signs each case response against RooflineOS's fresh challenge, request digest, completion digest, and run reference. Its v2 manifest claim pins the model artifact, runtime wheel and adapter build, and load parameters. Atlas verifies all ten response signatures and the exact allowlisted manifest, then replays its seven plan-review verifiers unchanged.

This was an exploratory end-to-end integration run. It reused the small synthetic 10-case triage suite and ran once; it is not a preregistered model comparison or an independently reviewed quality study. Task quality was 0.80, operator-supplied, exactly at the mission floor. Evaluator-observed sequential HTTP p50 was 363.947 ms and p95 was 765.145 ms over ten requests. These are not TTFT/TPOT, goodput, concurrency, energy, or cost measurements.

The final Atlas `DecisionReceipt` is `hold`, `claims_allowed=false`, and `execution_authorized=false`. The model/runtime manifest attestation is verified, while `model_identity_verified=false`, `target_identity_verified=false`, and `hardware_attested=false` remain explicit. The H100 PlanBundle candidate does not match the measured virtual CPU runtime.

## Fresh paired checkout on current main — 2026-12-07

A fresh RooflineOS worktree at `9994b47214a538b799e06754043aa8fcfdae3027` and Atlas worktree at `8dbffb83fb66a8f36d7dfe55c83d2502cb69af7a` reran the signed Qwen path. It completed ten pinned synthetic task cases with an operator-supplied score of `0.80`, passed five AgentOS verifiers, replayed the stored run, and produced an Atlas-held `DecisionReceipt`. Evaluator-host HTTP round-trip p50 was `417.644 ms` and p95 was `974.645 ms`; these are sequential client timings, not target TTFT/TPOT or concurrency measurements.

The Atlas feedback route also produced a distinct proposal and fixture curator decision (`accept`), with `claims_allowed=false` and `atlas_promotion_authorized=false`. This exercises the separate review record path; the fixture identity does not establish that a real person reviewed it. Model and target identity remain unverified, and the simulated H100 candidate still does not match the virtual CPU. Thus this rerun refreshes the software/provenance boundary only and does not clear serving acceptance.

The new immutable artifacts are in [`results/clean-pair-main9994-8dbffb/`](results/clean-pair-main9994-8dbffb). The offline verifier defaults to that revision-pinned bundle. To check the earlier December 4 bundle, pass its exact RooflineOS and Atlas revisions to `verify_evidence.py`.

## Exact revisions and pins

- RooflineOS implementation: `7be31911ac5e7eaaba9efe53b35549b790126b87`.
- Atlas AgentOS: `dfef75d78e4d231114cde2cb25e3497b820ca70a`.
- Task suite: `serving-agent-ops-triage:2026-12-04-v1`, SHA-256 `c56eb71fc94bcd94a1b5243e39db9ecd3929f3295a6bc8ff4eea23a6b030245d`.
- Qwen2.5 1.5B Q4_0 model artifact: SHA-256 `dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb`.
- llama-cpp-python 0.3.38 wheel: SHA-256 `9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426`.
- Runtime adapter plus wheel build digest: `da540e67dff32025fbd17f606401f9b50015eac4433489353e10cc2255d3b772`.
- Canonical target model manifest digest: `59146788203966310fad78d8a5fe4977dd1d3b33b29aa6d0d4e92137f0857b00`.
- RooflineOS stored report artifact: SHA-256 `bd2f75bdd32d81b9e93c98d33e47042af078d617970105ae8ba9c3bb3d07ebda`.

The operator host observation reports an AMD EPYC 9V74 label in a KVM guest with five exposed CPUs. The label is operator-supplied and does not attest the physical CPU identity or host. The trust policy and target key were created by the same bounded E2E invocation; they demonstrate the verifier path, not external target enrollment. The v2 signature binds operator-asserted artifact/runtime digests, but does not prove that those weights were active in device memory.

## Evidence bundle

[`results/clean-pair-7be3191/`](results/clean-pair-7be3191) contains the exact MissionSpec, PlanBundle, EvidenceBundle, RooflineOS ExperimentRun and receipt, target report, per-case public signatures, RooflineOS report public-key policy, target trust policy, Atlas ExecutionPlan, ExperimentRun, DecisionReceipt, replay summary, and public identity verification key. The bundle includes no private signing keys or completion text. The task suite itself remains pinned in the source tree by SHA-256.

Verify the bundle offline:

```sh
python3 platform/experiments/qwen-signed-manifest-crossrepo-2026-12-04/verify_evidence.py
```

To rerun the live journey from paired clean checkouts with the cached model and runtime installed:

```sh
FRONTIER_SIGNAL_ATLAS_ROOT=/path/to/frontier-signal-atlas \
ROOFLINE_PYTHON=/path/to/python-with-platform-dependencies \
ATLAS_PYTHON=/path/to/python-with-atlas-dependencies \
python3 platform/e2e/verify_cross_repo_plan_review.py \
  --attested-qwen-model /path/to/qwen2.5-1.5b-instruct-q4_0.gguf \
  --evidence-dir /path/to/new-evidence-directory
```

The runner refuses a model or runtime wheel whose hashes differ from the pinned artifacts. The synthetic challenge-bound journey remains in hosted CI; this cached-model path is a local acceptance run, not a GitHub-hosted model test.

## Remaining serving gate

This adds a real measured endpoint and signed model/runtime-manifest transport to the paired mission loop. It does not match the local AMD EPYC virtual CPU to the simulated H100 candidate, provide external target-key enrollment, verify active weights independently, include a human quality review, or compare a regime-aware router against the best static plan under offered load. Keep family acceptance open until a named supported target, representative held-out workload, matched plan, concurrency and resource gates, and rollback behavior pass from clean checkouts.

See the overall [platform acceptance record](../../../vision/acceptance/2026-12-04-platform-acceptance.md) and [family acceptance matrix](../../../vision/acceptance/platform-family-acceptance-matrix.md).
