from __future__ import annotations

import sqlite3
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import DB_PATH
from app.main import app


PLANNERS = (
    ("/api/v1/quant/recipes", "quant:read", "/api/v1/quant/compile", "quant:compile", {"model_family": "tenant-history"}, "quant_recipes"),
    ("/api/v1/edge/builds", "edge:read", "/api/v1/edge/synthesize", "edge:plan", {"sram_budget_kb": 256}, "edge_builds"),
    ("/api/v1/cluster/plans", "cluster:read", "/api/v1/cluster/plan", "cluster:plan", {"mode": "pretrain", "model_params_b": 70}, "cluster_plans"),
)


@pytest.mark.parametrize(("read_path", "read_scope", "write_path", "write_scope", "payload", "table"), PLANNERS)
def test_planner_histories_are_bounded_and_tenant_filtered(
    read_path, read_scope, write_path, write_scope, payload, table, signed_auth,
):
    suffix = uuid4().hex
    tenant_a, tenant_b = f"tenant:history-a:{suffix}", f"tenant:history-b:{suffix}"
    with sqlite3.connect(DB_PATH) as con:
        # Rows predating ownership migration remain hidden from scoped history.
        if table == "quant_recipes":
            con.execute("INSERT INTO quant_recipes (created_at, model_family, winner_method, mse_reduction_x, eval_gate_status, config_json) VALUES ('legacy', 'legacy', 'legacy', 0, 'unknown', '{}')")
            con.execute("INSERT INTO quant_recipes (created_at, model_family, winner_method, mse_reduction_x, eval_gate_status, config_json, owner_tenant_id) VALUES ('legacy-owned-unattributed', 'legacy', 'legacy', 0, 'unknown', '{}', ?)", (tenant_a,))
        elif table == "edge_builds":
            con.execute("INSERT INTO edge_builds (created_at, sram_budget_kb, peak_sram_kb, patch_grid, fits_sram, schedule_json) VALUES ('legacy', 1, 1, 'legacy', 0, '{}')")
            con.execute("INSERT INTO edge_builds (created_at, sram_budget_kb, peak_sram_kb, patch_grid, fits_sram, schedule_json, owner_tenant_id) VALUES ('legacy-owned-unattributed', 1, 1, 'legacy', 0, '{}', ?)", (tenant_a,))
        else:
            con.execute("INSERT INTO cluster_plans (created_at, model_params_b, num_gpus, dp, tp, pp, zero_stage, bubble_pct, hbm_per_gpu_gb) VALUES ('legacy', 1, 1, 1, 1, 1, 1, 0, 1)")
            con.execute("INSERT INTO cluster_plans (created_at, model_params_b, num_gpus, dp, tp, pp, zero_stage, bubble_pct, hbm_per_gpu_gb, owner_tenant_id) VALUES ('legacy-owned-unattributed', 1, 1, 1, 1, 1, 1, 0, 1, ?)", (tenant_a,))

    with TestClient(app) as client:
        assert client.get(read_path).status_code == 401
        assert client.get(read_path, headers=signed_auth(scopes=["unrelated:scope"])).status_code == 403
        assert client.get(read_path, headers=signed_auth(roles=["reader"], scopes=[read_scope])).status_code == 403

        for index in range(2):
            response = client.post(write_path, json={**payload, **({"model_family": f"{suffix}-{index}"} if table == "quant_recipes" else {})}, headers=signed_auth(tenant=tenant_a, scopes=[write_scope]))
            assert response.status_code == 200, response.text
        response = client.post(write_path, json=payload, headers=signed_auth(tenant=tenant_b, scopes=[write_scope]))
        assert response.status_code == 200, response.text

        headers_a = signed_auth(tenant=tenant_a, scopes=[read_scope])
        headers_b = signed_auth(tenant=tenant_b, scopes=[read_scope])
        first = client.get(read_path + "?limit=1", headers=headers_a)
        assert first.status_code == 200, first.text
        first_body = first.json()
        assert first_body["claims_allowed"] is False
        assert first_body["telemetry_mode"] == "simulated_physics_kernel"
        assert len(first_body["records"]) == 1
        assert first_body["next_before_id"] is not None
        assert first_body["records"][0]["owner_tenant_id"] == tenant_a

        second = client.get(f"{read_path}?limit=1&before_id={first_body['next_before_id']}", headers=headers_a)
        assert second.status_code == 200
        assert len(second.json()["records"]) == 1
        assert second.json()["next_before_id"] is None
        assert second.json()["records"][0]["id"] < first_body["records"][0]["id"]

        other = client.get(read_path, headers=headers_b)
        assert other.status_code == 200
        assert len(other.json()["records"]) == 1
        assert other.json()["records"][0]["owner_tenant_id"] == tenant_b
        assert "legacy" not in str(first_body["records"])
        assert client.get(read_path + "?limit=101", headers=headers_a).status_code == 422
        assert client.get(read_path + "?before_id=0", headers=headers_a).status_code == 422
