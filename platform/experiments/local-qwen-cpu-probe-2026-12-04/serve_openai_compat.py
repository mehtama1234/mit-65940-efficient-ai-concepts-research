"""Small local experiment adapter for llama-cpp-python; not a production service."""
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os

from llama_cpp import Llama


model = Llama(
    model_path=os.environ["MODEL_PATH"],
    n_ctx=2048,
    n_threads=4,
    n_batch=128,
    verbose=False,
)


class Handler(BaseHTTPRequestHandler):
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
            result = model.create_chat_completion(
                messages=request["messages"],
                max_tokens=min(int(request.get("max_tokens", 96)), 96),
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


ThreadingHTTPServer(("127.0.0.1", int(os.environ.get("PORT", "8080"))), Handler).serve_forever()
