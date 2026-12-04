"""Local synthetic OpenAI-compatible target for the cross-repository smoke test."""
from __future__ import annotations

import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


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
            request = json.loads(self.rfile.read(length))
            prompt = request["messages"][-1]["content"]
        except (json.JSONDecodeError, KeyError, IndexError, TypeError):
            self._reply(400, {"error": "invalid chat request"})
            return
        output = "synthetic-eval-miss" if prompt == "case-9" else "synthetic-eval-ok"
        self._reply(200, {"choices": [{"message": {"content": output}}]})

    def log_message(self, fmt: str, *args: object) -> None:
        return


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", int(sys.argv[1])), Handler)
    try:
        server.serve_forever()
    finally:
        server.server_close()
