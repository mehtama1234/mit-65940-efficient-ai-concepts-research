from __future__ import annotations

import json
import os
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker


def atlas_contract_root() -> Path:
    configured = os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT")
    if configured:
        return Path(configured) / "contracts" / "platform" / "v1"
    repo_root = Path(__file__).resolve().parents[3]
    return repo_root.parent / "frontier-signal-atlas" / "contracts" / "platform" / "v1"


def test_roofline_consumes_canonical_atlas_contracts_and_shared_fixtures() -> None:
    contract_root = atlas_contract_root()
    schema = json.loads((contract_root / "schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    examples = sorted((contract_root / "examples").glob("*.json"))
    documents = [json.loads(path.read_text(encoding="utf-8")) for path in examples]

    assert schema["$id"] == "urn:signal-desk:platform-contracts:1.0.0"
    assert {document["contract_type"] for document in documents} == {
        "EvidenceBundle", "MissionSpec", "PlanBundle", "ExperimentRun", "DecisionReceipt", "ExecutionPlan"
    }
    for document in documents:
        validator.validate(document)
