"""Small local experiment adapter for llama-cpp-python; not a production service."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from adapter_capabilities import CAPABILITIES, unsupported_control  # noqa: E402


model = None


class Handler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        if self.path not in ("/health", "/capabilities"):
            self.send_error(404)
            return
        body = json.dumps({
            "status": "ok",
            "adapter": "local-qwen-cpu-experiment",
            "capabilities": CAPABILITIES,
            "evidence_class": "operator_supplied",
        }, separators=(",", ":")).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self) -> None:
        if self.path != "/v1/chat/completions":
            self.send_error(404)
            return
        length = int(self.headers.get("Content-Length", "0"))
        if not 0 < length <= 65_536:
            self.send_error(413)
            return
        try:
            request = json.loads(self.rfile.read(length))
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_error(400, "Request body must be valid JSON")
            return
        rejection = unsupported_control(request)
        if rejection:
            status, response_body = rejection
            body = json.dumps(response_body, separators=(",", ":")).encode()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if model is None:
            self.send_error(503, "Local model is not initialized")
            return
        try:
            result = model.create_chat_completion(
                messages=request["messages"],
                max_tokens=int(request.get("max_tokens", 96)),
                temperature=0.0,
            )
            body = json.dumps(result, separators=(",", ":")).encode()
            status = 200
        except Exception:
            body = json.dumps({"error": "local inference failed"}).encode()
            status = 500
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt: str, *args: object) -> None:
        return


def main() -> None:
    global model
    from llama_cpp import Llama

    model = Llama(
        model_path=os.environ["MODEL_PATH"],
        n_ctx=2048,
        n_threads=4,
        n_batch=128,
        verbose=False,
    )
    ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()


if __name__ == "__main__":
    main()
