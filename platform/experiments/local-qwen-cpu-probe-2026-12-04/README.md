# Local Qwen CPU serving probe — 2026-12-04

This is a reproducible, local-model probe through RooflineOS's bounded OpenAI-compatible task evaluator. It is one small observation on a simple eight-case suite, not representative workload acceptance or a production adapter. The suite's observed score is **5/8 (0.625)**. The evaluator measured **78.957–148.531 ms per request** over those eight sequential cases and completed the suite in **0.977511 s**. No quality floor or target SLO was preregistered, so these values do not constitute a pass.

The target sent no RooflineOS endpoint attestation. The evaluator recorded `target_identity_verified=false` and `claims_allowed=false`; it did not prove that the served weights matched the operator-supplied label or identify the host hardware. This result is not joined to an Atlas decision or production receipt. No production action was taken.

## Pinned inputs

- RooflineOS evaluator revision: `4decad8802b40b97432b6a52bb69ce87489dfa1d`
- Task suite: [`task-suite.json`](task-suite.json), canonical SHA-256 `eb54f50cdd230542b1aeafefc2589938101b3ab7eb0f0d103a7eb4af8f8dea43`
- Runtime package: `llama-cpp-python==0.3.38`, CPU wheel SHA-256 `9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426`
- Model artifact: [`Qwen2.5-0.5B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), file `qwen2.5-0.5b-instruct-q4_0.gguf`, SHA-256 `7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed`
- Local runtime parameters: context 2,048; 4 inference threads; batch 128; temperature 0; up to 96 output tokens; sequential localhost requests
- Environment observed: Linux x86_64; 5 exposed CPUs (reported processor string `AMD EPYC 9V74 80-Core Processor`); no NVIDIA GPU/runtime available
- Target label: `local-loopback-qwen-cpu`; endpoint `http://127.0.0.1:8080`
- Evaluator invocation identifier: `serving-probe-replay-2026-12-04-02` (the task-report schema does not persist this field)
- Transcript digest: `8610aae594c960677af9e9faba91973e9a8a6465bf45d6bf388ea9ede5f6dc5e`

The [`experiment-manifest.json`](experiment-manifest.json) maps the invocation inputs to the evaluator report because the report schema itself does not persist the run reference. The evaluator's [`task-report.json`](task-report.json) preserves the per-case pass state and request durations without storing prompt completions. Five cases passed; `capital-canberra`, `animal-mammal`, and `water-h2o` failed. The result is deliberately not calibrated as a deployment SLO: it has eight cases, sequential local traffic, no sustained or concurrent load, no user task-quality floor, and no measured energy or peak memory.

The checked-in probe was then repeated from a clean detached checkout at RooflineOS revision `ffe5ca76149f04c85591608976e52b20909e6a5f`, using the same pinned model and runtime. The fresh-checkout report is [`fresh-checkout-task-report.json`](fresh-checkout-task-report.json): the same five cases passed, the same three failed, score remained 0.625, target identity remained unverified, and claims remained disabled. Its transcript digest differs because the evaluator creates a fresh challenge per run. `scripts/verify_site.py` also passed in that checkout. The manifest records the detached checkout revision, run identifier, result hash, and transcript hash.

## Reproduce

From the RooflineOS repository root, download and pin the model file:

```sh
mkdir -p /tmp/qwen-probe
curl -fL --output /tmp/qwen-probe/qwen2.5-0.5b-instruct-q4_0.gguf \
  'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_0.gguf'
sha256sum /tmp/qwen-probe/qwen2.5-0.5b-instruct-q4_0.gguf
```

Install the exact CPU runtime package into an isolated directory and start the bounded local shim:

```sh
python3 -m pip install --target /tmp/qwen-probe/python \
  'llama-cpp-python==0.3.38' \
  --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu
MODEL_PATH=/tmp/qwen-probe/qwen2.5-0.5b-instruct-q4_0.gguf \
  PYTHONPATH="/tmp/qwen-probe/python" \
  python3 platform/experiments/local-qwen-cpu-probe-2026-12-04/serve_openai_compat.py
```

In another shell, run the pinned suite through the RooflineOS evaluator (using a new run reference for each replay):

```sh
PYTHONPATH=platform/backend python3 \
  platform/experiments/local-qwen-cpu-probe-2026-12-04/run_probe.py \
  --run-ref serving-probe-replay-unique-id \
  --evaluator-revision "$(git rev-parse HEAD)" \
  --output /tmp/qwen-probe/task-report.json
```

The shim is an experiment fixture with no authentication or endpoint signing. Keep it bound to loopback. It ignores attestation headers and never manufactures an attestation. The evaluator's default task-target allowlist permits `127.0.0.1:8080`; no wider egress was enabled for this run.
