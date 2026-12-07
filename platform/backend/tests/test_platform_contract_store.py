from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from app.db import append_platform_contracts, init_db, platform_contract_records


def _contract(title: str) -> dict:
    return {
        "contract_type": "MissionSpec",
        "contract_version": "1.0.0",
        "id": "mission:append-only-test",
        "created_at": "2026-12-03T00:00:00Z",
        "producer": {"system": "signal_desk", "version": "fixture-1", "repository": "fixture", "revision": "fixture"},
        "title": title,
    }


def test_platform_contract_store_is_idempotent_versioned_and_append_only(tmp_path: Path):
    db_path = tmp_path / "platform-contracts.db"
    init_db(db_path)

    first = _contract("first immutable version")
    first_record = append_platform_contracts([(first, ["evidence:one"])], owner_tenant_id="tenant:a",
                                             created_by_subject="operator:a", db_path=db_path)[0]
    duplicate = append_platform_contracts([(first, ["evidence:one"])], owner_tenant_id="tenant:a",
                                          created_by_subject="operator:a", db_path=db_path)[0]
    assert duplicate["record_digest"] == first_record["record_digest"]

    second = _contract("second immutable version")
    append_platform_contracts([(second, ["evidence:two"])], owner_tenant_id="tenant:a",
                              created_by_subject="operator:a", db_path=db_path)
    append_platform_contracts([(first, ["evidence:other"])], owner_tenant_id="tenant:b",
                              created_by_subject="operator:b", db_path=db_path)
    history = platform_contract_records(first["id"], owner_tenant_id="tenant:a", db_path=db_path)
    assert len(history) == 2
    assert {entry["contract"]["title"] for entry in history} == {
        "first immutable version", "second immutable version"
    }
    assert history[0]["parent_ids"] == ["evidence:one"]
    assert all(len(entry["record_digest"]) == 64 for entry in history)
    assert len(platform_contract_records(first["id"], owner_tenant_id="tenant:b", db_path=db_path)) == 1
    assert platform_contract_records(first["id"], owner_tenant_id="tenant:missing", db_path=db_path) == []

    with sqlite3.connect(db_path) as connection:
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("UPDATE platform_contract_records SET contract_json = '{}' WHERE record_digest = ?", (first_record["record_digest"],))
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            connection.execute("DELETE FROM platform_contract_records WHERE record_digest = ?", (first_record["record_digest"],))

    # Simulate out-of-band database tampering after removing the local write guard.
    with sqlite3.connect(db_path) as connection:
        connection.execute("DROP TRIGGER platform_contract_records_no_update")
        connection.execute("UPDATE platform_contract_records SET contract_json = '{}' WHERE record_digest = ?", (first_record["record_digest"],))
    with pytest.raises(ValueError, match="integrity check failed"):
        platform_contract_records(first["id"], owner_tenant_id="tenant:a", db_path=db_path)


def test_legacy_platform_contract_rows_remain_unowned_and_hidden(tmp_path: Path):
    import hashlib
    import json

    db_path = tmp_path / "legacy-contracts.db"
    contract = _contract("legacy row")
    raw = json.dumps(contract, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    with sqlite3.connect(db_path) as connection:
        connection.execute("""
            CREATE TABLE platform_contract_records (
                record_digest TEXT PRIMARY KEY, contract_id TEXT NOT NULL, contract_type TEXT NOT NULL,
                contract_version TEXT NOT NULL, contract_json TEXT NOT NULL, parent_ids_json TEXT NOT NULL,
                recorded_at TEXT NOT NULL
            )
        """)
        connection.execute("INSERT INTO platform_contract_records VALUES (?, ?, ?, ?, ?, ?, ?)", (
            hashlib.sha256(raw.encode()).hexdigest(), contract["id"], contract["contract_type"],
            contract["contract_version"], raw, "[]", "2026-12-03T00:00:00Z",
        ))

    init_db(db_path)
    assert platform_contract_records(contract["id"], owner_tenant_id="tenant:a", db_path=db_path) == []
