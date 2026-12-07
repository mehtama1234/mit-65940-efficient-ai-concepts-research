# Workload-family execution blockers

Date: 2026-12-07

This is a snapshot of what the current Codex Cloud execution environment can exercise. It is not a claim that the organization has no external infrastructure. Re-run this inventory before accepting any externally supplied target evidence.

## Observed environment

- RooflineOS checkout: `2d87294b197bc8569cf3e671066219ac221f73f3`; Atlas checkout: `8dbffb83fb66a8f36d7dfe55c83d2502cb69af7a`.
- The host exposes five CPUs and reports an AMD EPYC 9V74 guest under KVM. The pinned local Qwen run independently records the host identity as operator-supplied and unverified.
- `/dev/nvidia0` is absent; `nvidia-smi` is not installed. No `/dev/video*`, `/dev/ttyUSB*`, `/dev/ttyACM*`, or `/dev/kvm` device was exposed to this container.
- The Cloud environment reports no injected secrets, runtime variables, or outbound identities. Its network is unrestricted, but no customer target, fleet credentials, or governed signing-key enrollment was provided.
- The filesystem had about 242 MB free during this inventory. Large model, accelerator-runtime, and cluster experiments cannot be added safely without more storage.

## Follow-up implementation and fresh pair — 2026-12-07

- RooflineOS `main` is now `d448a05fdd3be6dcd86a3f81b8cfd6bbcde70356`; Atlas `main` remains `8dbffb83fb66a8f36d7dfe55c83d2502cb69af7a`. PRs #8–#12 added evidence-pinned, held MissionSpec compilers for all five families and refreshed the serving journey. These compile deterministic simulated alternatives only; they do not clear any named-target family gate.
- A fresh paired checkout of RooflineOS `9994b47214a538b799e06754043aa8fcfdae3027` and Atlas `8dbffb83fb66a8f36d7dfe55c83d2502cb69af7a` completed the ten-case local Qwen journey, five AgentOS verifiers, replay, and separate Atlas proposal/fixture-curator route. The receipt stayed `hold` with claims and execution disabled. Task quality remains operator-supplied on a synthetic suite; target, hardware, and real reviewer identity remain unverified. See the [revision-pinned evidence](../../platform/experiments/qwen-signed-manifest-crossrepo-2026-12-04/README.md).
- A fresh check found no `/dev/nvidia*`, `/dev/video*`, `/dev/ttyUSB*`, `/dev/ttyACM*`, or `/dev/kvm` devices, and `nvidia-smi` is unavailable. Current Cloud configuration reports no secrets, runtime variables, or outbound identities. Network access is unrestricted, but no governed target credentials or target enrollment were supplied. After temporary checkout cleanup, about 452 MB remained free; this does not support adding large model, accelerator, or cluster artifacts.
- These observations leave the family blockers below open. Do not treat the current implementation and local proof as measured family support or as authenticated human learning.

## Gate-specific blockers and exit evidence

| Family | Blocker in this environment | Evidence required to clear it |
|---|---|---|
| Regime-aware serving | The local CPU does not match the H100 candidate in the plan. The only fresh paired Qwen run uses a synthetic suite, an operator-created target key, and sequential client timing. | A representative workload trace; independently enrolled model, runtime, and target identities; a named target matching the plan; preregistered quality/SLO gates; fixed versus adaptive offered-load comparison with concurrency and per-case outcomes; independent review and immutable receipt. |
| Precision and outlier compilation | No full-precision source checkpoint, pinned calibration corpus, target compiler/runtime, or accelerator is available here. An already quantized GGUF file cannot serve as the original-precision baseline. | Source checkpoint and calibration hashes; pinned recipe/compiler; executable baseline/default/selected artifacts on a named target; matched task-retention, compile, latency/throughput, and memory results; independently reviewable receipt. |
| Edge and robotics | No named edge board, device interface, or sensor/control-loop harness is attached. | Named board or explicitly identified emulator; pinned model, compiler and sensor/control workload; baseline and candidate execution; deadline/jitter, memory, energy, thermal, and recovery evidence where applicable; safety review. |
| Realtime visual and video | No target visual runtime or pinned representative clip set and blind review process is available. | Pinned source assets and pipeline; named model/runtime/device; matched baseline/candidate runs; frame latency and memory data; temporal and perceptual rubric with blind human review and disagreement recorded. |
| Cluster training and post-training | No multi-node accelerator cluster, pinned dataset split, or training job identity is attached. | Named cluster and topology; pinned model/data/recipe; bounded baseline and candidate jobs; held-out task quality, convergence, step time, memory, communication, recovery, and cost/energy evidence. |

## Shared controls still needed for any externally run gate

Provision a real issuer with tenant mapping and revocation, independently governed target/report keys, least-privilege adapter credentials, target-backed telemetry, an independent human meaning reviewer, and an auditable rollback path before any production write or claim promotion. The local fixture identities in the Qwen acceptance record do not satisfy these requirements.

Until those inputs are available, local work can validate schemas, authorization boundaries, deterministic planners, bounded adapters, evidence lineage, and hold receipts. Such results remain implementation evidence; they do not clear family acceptance.
