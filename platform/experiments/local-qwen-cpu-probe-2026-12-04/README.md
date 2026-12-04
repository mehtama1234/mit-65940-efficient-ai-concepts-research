# Local Qwen CPU model-size probe — 2026-12-04

This is an exploratory comparison of two local models through RooflineOS's bounded OpenAI-compatible evaluator, on the same simple eight-case suite and CPU host. It is not representative workload acceptance or a production adapter. Neither run had a preregistered task-quality floor, target SLO, or warmup protocol.

| Model artifact | Cases passed | Observed per-request latency range | Suite wall time |
|---|---:|---:|---:|
| Qwen2.5-0.5B-Instruct Q4_0 | 5/8 (0.625) | 78.957–148.531 ms | 0.977511 s |
| Qwen2.5-1.5B-Instruct Q4_0 | 6/8 (0.75) | 199.380–422.221 ms | 2.235048 s |

The larger model passed one more case and took longer on this single sequential run. This is not a model recommendation: the suite is tiny, results are single-run, no warmup was performed, and the system-level identity and load measurements needed to turn this into a mission comparison are missing.

The target sent no RooflineOS endpoint attestation. The evaluator recorded `target_identity_verified=false` and `claims_allowed=false`; it did not prove that the served weights matched the operator-supplied label or identify the host hardware. This result is not joined to an Atlas decision or production receipt. No production action was taken.

## Pinned inputs

- RooflineOS evaluator revision: `4decad8802b40b97432b6a52bb69ce87489dfa1d`
- Task suite: [`task-suite.json`](task-suite.json), canonical SHA-256 `eb54f50cdd230542b1aeafefc2589938101b3ab7eb0f0d103a7eb4af8f8dea43`
- Runtime package: `llama-cpp-python==0.3.38`, CPU wheel SHA-256 `9a27213ff2b65614f3a25d87cf1721829588ed475650e84ded16a8dedb033426`
- Model artifact: [`Qwen2.5-0.5B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF), file `qwen2.5-0.5b-instruct-q4_0.gguf`, SHA-256 `7671c0c304e6ce5a7fc577bcb12aba01e2c155cc2efd29b2213c95b18edaf6ed`
- Comparison artifact: [`Qwen2.5-1.5B-Instruct-GGUF`](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF), file `qwen2.5-1.5b-instruct-q4_0.gguf`, SHA-256 `dcd819ff094852c38faba6873d8ff0c9d51eadb2844539e52042ae5d647bbfdb`
- Local runtime parameters: context 2,048; 4 inference threads; batch 128; temperature 0; up to 96 output tokens; sequential localhost requests
- Environment observed: Linux x86_64; 5 exposed CPUs (reported processor string `AMD EPYC 9V74 80-Core Processor`); no NVIDIA GPU/runtime available
- Target label: `local-loopback-qwen-cpu`; endpoint `http://127.0.0.1:8080`
- Evaluator invocation identifier: `serving-probe-replay-2026-12-04-02` (the task-report schema does not persist this field)
- Transcript digest: `8610aae594c960677af9e9faba91973e9a8a6465bf45d6bf388ea9ede5f6dc5e`
- Comparison invocation identifier: `serving-probe-qwen15b-2026-12-04-01`; transcript digest `ec93e7b726bca4a88f42bb1c4bcb2bc8cc7c0c08174e6a7a142d4b45e9e899f7`

The [`experiment-manifest.json`](experiment-manifest.json) maps invocation inputs to both reports because the report schema does not persist the run reference. [`task-report.json`](task-report.json) is the 0.5B result; [`qwen15b-task-report.json`](qwen15b-task-report.json) is the 1.5B result. The 0.5B passed `sum-42`, `word-winter`, `word-blue`, `sum-7`, and `month-june`. The 1.5B also passed `capital-canberra`; both missed `animal-mammal` and `water-h2o`. Reports retain per-case pass state and request durations without storing prompt completions.

The checked-in probe was then repeated from a clean detached checkout at RooflineOS revision `ffe5ca76149f04c85591608976e52b20909e6a5f`, using the same pinned model and runtime. The fresh-checkout report is [`fresh-checkout-task-report.json`](fresh-checkout-task-report.json): the same five cases passed, the same three failed, score remained 0.625, target identity remained unverified, and claims remained disabled. Its transcript digest differs because the evaluator creates a fresh challenge per run. `scripts/verify_site.py` also passed in that checkout. The manifest records the detached checkout revision, run identifier, result hash, and transcript hash.

## Reproduce

From the RooflineOS repository root, download and pin the model file:

```sh
mkdir -p /tmp/qwen-probe
curl -fL --output /tmp/qwen-probe/qwen2.5-0.5b-instruct-q4_0.gguf \
  'https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_0.gguf'
sha256sum /tmp/qwen-probe/qwen2.5-0.5b-instruct-q4_0.gguf
```

Install the exact CPU runtime package into an isolated directory. For each model file, set `MODEL_PATH` to that file and start the bounded local shim:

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

For the 1.5B result, download the second model file listed above, stop the first shim, restart it with `MODEL_PATH` set to the 1.5B file, then run:

```sh
PYTHONPATH=platform/backend python3 \
  platform/experiments/local-qwen-cpu-probe-2026-12-04/run_probe.py \
  --run-ref serving-probe-qwen15b-unique-id \
  --model-id Qwen2.5-1.5B-Instruct-Q4_0 \
  --evaluator-revision "$(git rev-parse HEAD)" \
  --output /tmp/qwen-probe/qwen15b-task-report.json
```

The shim is an experiment fixture with no authentication or endpoint signing. Keep it bound to loopback. It ignores attestation headers and never manufactures an attestation. The evaluator's default task-target allowlist permits `127.0.0.1:8080`; no wider egress was enabled for these runs. Neither model's weights or host hardware are cryptographically bound to the operator labels. No mission receipt, Atlas review, production write, sustained-load measurement, peak-memory observation, or energy measurement was produced.

## Adapter capability boundary

The local experiment adapter now serves `GET /capabilities` and advertises dynamic speculative decoding, streaming, target response attestation, model identity verification, and hardware attestation as unsupported. It explicitly rejects non-empty `extra_body` controls with HTTP 422 instead of silently ignoring the router's speculative-decoding flag. It also rejects streaming, nonzero temperature, and token limits outside its configured 1–256 range.

The adapter test suite uses a stub model and verifies both the capability response and HTTP 422 behavior without loading the 1.5B artifact:

```sh
pytest -q platform/experiments/local-qwen-cpu-probe-2026-12-04/test_adapter_capabilities.py platform/experiments/local-qwen-cpu-probe-2026-12-04/test_adapter_http.py
```

This makes the experiment boundary explicit. The local Qwen endpoint cannot validate the RooflineOS adaptive speculation policy or satisfy the serving-family target contract.

The adapter was also exercised with the cached 0.5B Qwen CPU model. Its capability endpoint reported dynamic speculation disabled, and the router's `use_speculative_decoding=true` control received HTTP 422 with `extra_body_controls_not_supported`. The ordinary eight-case evaluator request completed at score 0.625; target identity and claims remained false. This smoke is not a serving-policy comparison or acceptance result. The report and hash-pinned sidecar are in [adapter-capability-smoke-2026-12-04](results/adapter-capability-smoke-2026-12-04/manifest.json).

Verify the saved report and local cached model/runtime hashes with:

```sh
python3 platform/experiments/local-qwen-cpu-probe-2026-12-04/verify_adapter_smoke.py --model-root /workspace/scratch/llama-runtime
```
