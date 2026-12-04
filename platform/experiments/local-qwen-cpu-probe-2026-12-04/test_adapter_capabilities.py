"""Unit checks for the experiment shim's explicit capability boundary."""
from __future__ import annotations

import importlib.util
from pathlib import Path


MODULE = Path(__file__).with_name("adapter_capabilities.py")
SPEC = importlib.util.spec_from_file_location("adapter_capabilities", MODULE)
assert SPEC and SPEC.loader
adapter_capabilities = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(adapter_capabilities)


def test_declared_capabilities_keep_claims_and_identity_disabled() -> None:
    caps = adapter_capabilities.CAPABILITIES
    assert caps["openai_chat_completions"] is True
    assert caps["dynamic_speculative_decoding"] is False
    assert caps["target_response_attestation"] is False
    assert caps["model_identity_verified"] is False
    assert caps["hardware_attestation"] is False
    assert caps["claims_allowed"] is False


def test_rejects_speculation_and_other_extra_body_controls() -> None:
    for value in (True, False, {"use_speculative_decoding": True}):
        status, body = adapter_capabilities.unsupported_control({
            "model": "operator-label", "messages": [], "extra_body": value,
        })
        assert status == 422
        assert body["error"]["code"] == "extra_body_controls_not_supported"


def test_rejects_controls_the_adapter_would_silently_ignore_or_change() -> None:
    cases = [
        ({"stream": True}, "streaming_not_supported"),
        ({"temperature": 0.5}, "temperature_not_supported"),
        ({"max_tokens": 257}, "max_tokens_out_of_range"),
        ({"max_tokens": True}, "max_tokens_out_of_range"),
    ]
    for values, code in cases:
        status, body = adapter_capabilities.unsupported_control({
            "model": "operator-label", "messages": [], **values,
        })
        assert status == 422
        assert body["error"]["code"] == code


def test_accepts_preregistered_bounded_evaluator_request() -> None:
    assert adapter_capabilities.unsupported_control({
        "model": "operator-label",
        "messages": [{"role": "user", "content": "hello"}],
        "stream": False,
        "max_tokens": 96,
    }) is None
