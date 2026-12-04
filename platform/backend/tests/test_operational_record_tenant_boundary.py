from __future__ import annotations

import sqlite3
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.db import init_db, log_simulation_run
from app.main import app


@pytest.mark.parametrize(("path", "scope", "payload", "table"), [
    ("/api/v1/quant/compile", "quant:compile", {"model_family": "tenant-boundary-test"}, "quant_recipes"),
    ("/api/v1/edge/synthesize", "edge:plan", {"sram_budget_kb": 256}, "edge_builds"),
    ("/api/v1/cluster/plan", "cluster:plan", {"mode": "pretrain", "model_params_b": 70}, "cluster_plans"),
])
def test_persisted_planner_writes_require_scope_and_store_tenant(path, scope, payload, table, signed_auth):
    suffix = uuid4().hex
    subject_a, subject_b = f"operator:a:{suffix}", f"operator:b:{suffix}"
    with TestClient(app) as client:
        assert client.post(path, json=payload).status_code == 401
        assert client.post(path, json=payload, headers=signed_auth(scopes=["unrelated:scope"])).status_code == 403
        assert client.post(path, json=payload, headers=signed_auth(roles=["reader"], scopes=[scope])).status_code == 403
        first = client.post(path, json=payload, headers=signed_auth(tenant=f"tenant:op-a:{suffix}", subject=subject_a, scopes=[scope]))
        second = client.post(path, json=payload, headers=signed_auth(tenant=f"tenant:op-b:{suffix}", subject=subject_b, scopes=[scope]))
        assert first.status_code == second.status_code == 200

    from app.config import DB_PATH
    with sqlite3.connect(DB_PATH) as con:
        rows = con.execute(
            f"SELECT owner_tenant_id, created_by_subject FROM {table} WHERE created_by_subject IN (?, ?) ORDER BY created_by_subject",
            (subject_a, subject_b),
        ).fetchall()
    assert rows == [(f"tenant:op-a:{suffix}", subject_a), (f"tenant:op-b:{suffix}", subject_b)]


def test_quant_edge_cluster_records_migrate_and_are_append_only(tmp_path):
    db_path = tmp_path / "old-roofline.db"
    with sqlite3.connect(db_path) as con:
        con.executescript("""
            CREATE TABLE quant_recipes (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL);
            CREATE TABLE edge_builds (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL);
            CREATE TABLE cluster_plans (id INTEGER PRIMARY KEY, created_at TEXT NOT NULL);
        """)
    init_db(db_path)
    with sqlite3.connect(db_path) as con:
        for table in ("quant_recipes", "edge_builds", "cluster_plans"):
            columns = {row[1] for row in con.execute(f"PRAGMA table_info({table})")}
            indexes = {row[1] for row in con.execute(f"PRAGMA index_list({table})")}
            assert {"owner_tenant_id", "created_by_subject"} <= columns
            assert f"{table}_owner_id" in indexes
            con.execute(f"INSERT INTO {table} (created_at, owner_tenant_id, created_by_subject) VALUES ('now', 'tenant:test', 'user:test')")
            row_id = con.execute(f"SELECT id FROM {table}").fetchone()[0]
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                con.execute(f"UPDATE {table} SET owner_tenant_id = 'tenant:other' WHERE id = ?", (row_id,))
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                con.execute(f"DELETE FROM {table} WHERE id = ?", (row_id,))


@pytest.mark.parametrize("module", [
    "serving", "live_router_bench", "router_fleet_status", "router_fleet_policy_denied",
])
def test_private_serving_ledger_modules_are_hidden_and_tenant_filtered(module, signed_auth):
    from uuid import uuid4

    suffix = uuid4().hex
    owner, outsider = f"tenant:serving:{suffix}", f"tenant:other:{suffix}"
    private_id = log_simulation_run(
        module, "router_fleet", {}, {"claims_allowed": False}, False,
        owner_tenant_id=owner, created_by_subject=f"operator:{suffix}",
    )
    legacy_id = log_simulation_run(module, "router_fleet", {}, {"legacy": True}, False)
    with TestClient(app) as client:
        anonymous = client.get(f"/api/v1/ledger/runs?module={module}").json()
        owned_headers = signed_auth(tenant=owner, scopes=["ledger:read"])
        other_headers = signed_auth(tenant=outsider, scopes=["ledger:read"])
        owned = client.get(f"/api/v1/ledger/runs?module={module}", headers=owned_headers).json()
        other = client.get(f"/api/v1/ledger/runs?module={module}", headers=other_headers).json()
        assert private_id not in {row["id"] for row in anonymous["runs"]}
        assert legacy_id not in {row["id"] for row in anonymous["runs"]}
        assert private_id in {row["id"] for row in owned["runs"]}
        assert legacy_id not in {row["id"] for row in owned["runs"]}
        assert private_id not in {row["id"] for row in other["runs"]}
        assert client.get(f"/api/v1/ledger/diff?run_a={private_id}&run_b={private_id}", headers=owned_headers).status_code == 200
        assert client.get(f"/api/v1/ledger/diff?run_a={private_id}&run_b={private_id}", headers=other_headers).status_code == 404
