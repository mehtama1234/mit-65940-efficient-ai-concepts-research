"""Runtime access to the pinned Atlas-owned platform wire contracts."""
from __future__ import annotations

import json
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker, ValidationError

from app.config import REPO_ROOT


def contract_root() -> Path:
    configured = os.environ.get("FRONTIER_SIGNAL_ATLAS_ROOT")
    if configured:
        return Path(configured).expanduser().resolve() / "contracts/platform/v1"
    return (REPO_ROOT.parent / "frontier-signal-atlas/contracts/platform/v1").resolve()


@lru_cache(maxsize=1)
def _validator() -> Draft202012Validator:
    schema_path = contract_root() / "schema.json"
    schema = json.loads(schema_path.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    return Draft202012Validator(schema, format_checker=FormatChecker())


def validate_contract(value: dict[str, Any]) -> None:
    _validator().validate(value)


def contract_validation_error(value: dict[str, Any]) -> str | None:
    try:
        validate_contract(value)
    except FileNotFoundError:
        return "Pinned Atlas platform contract schema is unavailable"
    except ValidationError as exc:
        location = ".".join(str(part) for part in exc.absolute_path)
        return f"{location + ': ' if location else ''}{exc.message}"
    return None


@lru_cache(maxsize=1)
def producer_revision() -> str:
    configured = os.environ.get("ROOFLINEOS_REVISION")
    if configured and configured.strip():
        return configured.strip()
    try:
        status = subprocess.run(
            ["git", "status", "--porcelain", "--untracked-files=all"], cwd=REPO_ROOT,
            check=True, capture_output=True, text=True, timeout=2,
        )
        if status.stdout.strip():
            return "unknown"
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, check=True,
            capture_output=True, text=True, timeout=2,
        )
        revision = result.stdout.strip()
        return revision or "unknown"
    except (OSError, subprocess.SubprocessError):
        return "unknown"
