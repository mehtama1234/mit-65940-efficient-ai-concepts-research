"""HTTP-level checks for the local Qwen shim using a stub model implementation."""
from __future__ import annotations

from http.client import HTTPConnection
import importlib.util
import json
from pathlib import Path
from threading import Thread
from http.server import ThreadingHTTPServer


SOURCE = Path(__file__).with_name("serve_openai_compat.py")
SPEC = importlib.util.spec_from_file_location("serve_openai_compat_test", SOURCE)
assert SPEC and SPEC.loader
adapter = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter)


class StubModel:
    def __init__(self) -> None:
        self.calls = []

    def create_chat_completion(self, **kwargs):
        self.calls.append(kwargs)
        return {"choices": [{"message": {"content": "stub response"}}]}


def request(server: ThreadingHTTPServer, method: str, path: str, payload=None):
    connection = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
    body = None if payload is None else json.dumps(payload)
    connection.request(method, path, body=body, headers={"Content-Type": "application/json"})
    response = connection.getresponse()
    result = response.status, json.loads(response.read())
    connection.close()
    return result


def test_http_capabilities_and_unsupported_speculation_fail_closed() -> None:
    model = StubModel()
    adapter.model = model
    server = ThreadingHTTPServer(("127.0.0.1", 0), adapter.Handler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, capability_response = request(server, "GET", "/capabilities")
        assert status == 200
        caps = capability_response["capabilities"]
        assert caps["dynamic_speculative_decoding"] is False
        assert caps["target_response_attestation"] is False
        assert caps["claims_allowed"] is False

        status, rejected = request(server, "POST", "/v1/chat/completions", {
            "model": "operator-label",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": False,
            "max_tokens": 96,
            "extra_body": {"use_speculative_decoding": True},
        })
        assert status == 422
        assert rejected["error"]["code"] == "extra_body_controls_not_supported"
        assert model.calls == []

        status, accepted = request(server, "POST", "/v1/chat/completions", {
            "model": "operator-label",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": False,
            "max_tokens": 96,
        })
        assert status == 200
        assert accepted["choices"][0]["message"]["content"] == "stub response"
        assert len(model.calls) == 1
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
