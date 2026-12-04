"""Local Qwen OpenAI-compatible target that signs v2 response claims for E2E review."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import jwt
from llama_cpp import Llama


MODEL_PATH = Path(os.environ["MODEL_PATH"])
RUNTIME_WHEEL_PATH = Path(os.environ["RUNTIME_WHEEL_PATH"])
MODEL_ID = os.environ["MODEL_ID"]
TARGET_ID = os.environ["TARGET_ID"]
KEY_ID = os.environ["TARGET_KEY_ID"]
PRIVATE_KEY = os.environ["TARGET_PRIVATE_KEY_PEM"]
ARTIFACT_SHA256 = os.environ["MODEL_ARTIFACT_SHA256"]
RUNTIME_BUILD_SHA256 = os.environ["RUNTIME_BUILD_SHA256"]
MODEL_MANIFEST_SHA256 = os.environ["MODEL_MANIFEST_SHA256"]
MODEL_MANIFEST = json.loads(os.environ["MODEL_MANIFEST_JSON"])
PORT = int(sys.argv[1])


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


if sha256_file(MODEL_PATH) != ARTIFACT_SHA256:
    raise RuntimeError("model artifact changed after the launcher's preflight hash")
runtime_build = hashlib.sha256(json.dumps({
    "adapter_sha256": sha256_file(Path(__file__)),
    "wheel_sha256": sha256_file(RUNTIME_WHEEL_PATH),
}, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
if runtime_build != RUNTIME_BUILD_SHA256:
    raise RuntimeError("runtime adapter or wheel does not match the signed runtime build digest")
if (MODEL_MANIFEST.get("model_id") != MODEL_ID
        or MODEL_MANIFEST.get("model_artifact_sha256") != ARTIFACT_SHA256
        or MODEL_MANIFEST.get("runtime_build_sha256") != RUNTIME_BUILD_SHA256
        or hashlib.sha256(json.dumps(MODEL_MANIFEST, sort_keys=True, separators=(",", ":")).encode()).hexdigest() != MODEL_MANIFEST_SHA256):
    raise RuntimeError("model manifest does not match the runtime-pinned model and build")

model = Llama(
    model_path=str(MODEL_PATH),
    n_ctx=2048,
    n_threads=4,
    n_batch=128,
    verbose=False,
)


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path != "/health":
            self.send_error(404)
            return
        self._json(200, {"status": "ok", "target_id": TARGET_ID, "model_id": MODEL_ID})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        required_headers = (
            "X-RooflineOS-Target-Challenge", "X-RooflineOS-Case-ID",
            "X-RooflineOS-Request-SHA256", "X-RooflineOS-Run-Ref",
            "X-RooflineOS-Target-Origin",
        )
        if any(not self.headers.get(name) for name in required_headers):
            self.send_error(400, "missing RooflineOS challenge headers")
            return
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 65536:
            self.send_error(413)
            return
        try:
            request = json.loads(self.rfile.read(length))
            if request.get("model") != MODEL_ID:
                self.send_error(400, "requested model does not match the pinned target model")
                return
            generated = model.create_chat_completion(
                messages=request["messages"],
                max_tokens=min(int(request.get("max_tokens", 96)), 96),
                temperature=0.0,
            )
            output = generated["choices"][0]["message"]["content"]
            claims = {
                "attestation_type": "signal-desk.target-response",
                "attestation_version": 2,
                "iss": TARGET_ID,
                "sub": TARGET_ID,
                "aud": "signal-desk-target-response-v2",
                "iat": int(time.time()),
                "exp": int(time.time()) + 120,
                "challenge": self.headers["X-RooflineOS-Target-Challenge"],
                "case_id": self.headers["X-RooflineOS-Case-ID"],
                "request_sha256": self.headers["X-RooflineOS-Request-SHA256"],
                "completion_sha256": hashlib.sha256(output.encode()).hexdigest(),
                "run_ref": self.headers["X-RooflineOS-Run-Ref"],
                "target_origin": self.headers["X-RooflineOS-Target-Origin"],
                "model_id": MODEL_ID,
                "model_artifact_sha256": MODEL_MANIFEST["model_artifact_sha256"],
                "runtime_build_sha256": MODEL_MANIFEST["runtime_build_sha256"],
                "model_manifest_sha256": MODEL_MANIFEST_SHA256,
            }
            generated["rooflineos_target_attestation"] = jwt.encode(
                claims, PRIVATE_KEY, algorithm="RS256", headers={"kid": KEY_ID},
            )
            self._json(200, generated)
        except Exception as exc:
            self._json(500, {"error": type(exc).__name__})

    def _json(self, status: int, value: dict) -> None:
        body = json.dumps(value, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args) -> None:
        return


ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
