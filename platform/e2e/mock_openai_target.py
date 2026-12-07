"""Local synthetic OpenAI-compatible target for the cross-repository smoke test."""
from __future__ import annotations

import json
import hashlib
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import jwt


class Handler(BaseHTTPRequestHandler):
    def _reply(self, status: int, value: dict) -> None:
        payload = json.dumps(value, separators=(",", ":")).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def do_GET(self) -> None:
        if self.path == "/health":
            self._reply(200, {"status": "ok", "target_kind": "synthetic_test_double"})
        else:
            self._reply(404, {"error": "not found"})

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self._reply(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 65_536:
            self._reply(413, {"error": "request size is outside the test limit"})
            return
        try:
            request_bytes = self.rfile.read(length)
            request = json.loads(request_bytes)
            prompt = request["messages"][-1]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError):
            self._reply(400, {"error": "invalid chat request"})
            return
        output = "synthetic-eval-miss" if prompt == "case-9" else "synthetic-eval-ok"
        target_id = os.environ["SYNTHETIC_TARGET_ID"]
        challenge = self.headers.get("X-RooflineOS-Target-Challenge", "")
        attestation_version = self.headers.get("X-RooflineOS-Target-Attestation-Version", "")
        if attestation_version not in {"1", "2", "3"}:
            self._reply(400, {"error": "unsupported target-attestation version"})
            return
        case_id = self.headers.get("X-RooflineOS-Case-ID", "")
        request_sha256 = hashlib.sha256(json.dumps(
            request, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ).encode()).hexdigest()
        completion_sha256 = hashlib.sha256(output.encode()).hexdigest()
        if request_sha256 != self.headers.get("X-RooflineOS-Request-SHA256"):
            self._reply(400, {"error": "request digest mismatch"})
            return
        claims = {
            "attestation_type": "signal-desk.target-response", "attestation_version": int(attestation_version),
            "iss": target_id, "sub": target_id, "aud": f"signal-desk-target-response-v{attestation_version}",
            "iat": int(time.time()), "exp": int(time.time()) + 120,
            "challenge": challenge, "case_id": case_id, "request_sha256": request_sha256,
            "completion_sha256": completion_sha256,
            "run_ref": self.headers.get("X-RooflineOS-Run-Ref"),
            "target_origin": self.headers.get("X-RooflineOS-Target-Origin"),
        }
        if attestation_version == "2":
            claims["model_id"] = request["model"]
            claims.update({
                "model_artifact_sha256": os.environ["SYNTHETIC_MODEL_ARTIFACT_SHA256"],
                "runtime_build_sha256": os.environ["SYNTHETIC_RUNTIME_BUILD_SHA256"],
                "model_manifest_sha256": os.environ["SYNTHETIC_MODEL_MANIFEST_SHA256"],
            })
        elif attestation_version == "1":
            claims["model_id"] = request["model"]
        elif attestation_version == "3":
            fallback = case_id.endswith(("0", "2", "4", "6", "8"))
            claims.update({
                "router_id": request["model"],
                "route_plan_sha256": "4" * 64,
                "selected_candidate_id": "candidate-fallback" if fallback else "candidate-primary",
                "model_id": "synthetic-fallback-model" if fallback else "synthetic-primary-model",
                "model_artifact_sha256": "5" * 64 if fallback else os.environ["SYNTHETIC_MODEL_ARTIFACT_SHA256"],
                "runtime_build_sha256": os.environ["SYNTHETIC_RUNTIME_BUILD_SHA256"],
                "model_manifest_sha256": os.environ["SYNTHETIC_MODEL_MANIFEST_SHA256"],
            })
        token = jwt.encode(
            claims, os.environ["SYNTHETIC_TARGET_PRIVATE_KEY_PEM"], algorithm="RS256",
            headers={"kid": os.environ["SYNTHETIC_TARGET_KEY_ID"]},
        )
        self._reply(200, {
            "choices": [{"message": {"content": output}}],
            "rooflineos_target_attestation": token,
        })

    def log_message(self, fmt: str, *args: object) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
