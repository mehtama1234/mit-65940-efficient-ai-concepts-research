from __future__ import annotations

import json
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker, ValidationError


CONTRACT = Path(__file__).resolve().parents[3] / "contracts/target-response-attestation/v1"
SCHEMA = json.loads((CONTRACT / "schema.json").read_text(encoding="utf-8"))
VALIDATOR = Draft202012Validator(SCHEMA, format_checker=FormatChecker())


def test_target_response_attestation_v1_schema_and_shared_fixtures() -> None:
    Draft202012Validator.check_schema(SCHEMA)
    valid = json.loads((CONTRACT / "fixtures/valid-claims.json").read_text(encoding="utf-8"))
    VALIDATOR.validate(valid)

    unsupported = json.loads((CONTRACT / "fixtures/invalid-unsupported-version.json").read_text(encoding="utf-8"))
    with pytest.raises(ValidationError):
        VALIDATOR.validate(unsupported)
