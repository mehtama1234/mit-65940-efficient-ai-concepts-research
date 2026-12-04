"""Request capability checks for the deliberately limited local Qwen adapter."""
from __future__ import annotations

from typing import Any


CAPABILITIES = {
    "openai_chat_completions": True,
    "streaming": False,
    "max_output_tokens": 256,
    "dynamic_speculative_decoding": False,
    "target_response_attestation": False,
    "model_identity_verified": False,
    "hardware_attestation": False,
    "claims_allowed": False,
}


def unsupported_control(request: Any) -> tuple[int, dict[str, Any]] | None:
    """Return an explicit HTTP error for controls this adapter would otherwise ignore."""
    if not isinstance(request, dict):
        return 400, {"error": {"type": "invalid_request", "message": "Request body must be a JSON object."}}
    if request.get("stream") is True:
        return 422, {"error": {"type": "unsupported_feature", "code": "streaming_not_supported", "message": "This adapter only supports non-streaming chat completions."}}
    extra_body = request.get("extra_body")
    if extra_body not in (None, {}):
        return 422, {"error": {"type": "unsupported_feature", "code": "extra_body_controls_not_supported", "message": "This adapter does not apply extra_body controls, including speculative-decoding policy."}}
    if "temperature" in request and request["temperature"] != 0:
        return 422, {"error": {"type": "unsupported_feature", "code": "temperature_not_supported", "message": "This adapter is pinned to temperature=0."}}
    max_tokens = request.get("max_tokens", 256)
    if not isinstance(max_tokens, int) or isinstance(max_tokens, bool) or not 1 <= max_tokens <= 256:
        return 422, {"error": {"type": "unsupported_feature", "code": "max_tokens_out_of_range", "message": "This adapter supports max_tokens from 1 through 256."}}
    return None
