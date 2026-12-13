"""Lightweight SQLite persistence for RooflineOS runs, regime events, recipes, edge builds, and cluster plans."""
from __future__ import annotations

import json
import hashlib
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.config import DB_PATH


PRIVATE_LEDGER_MODULES = (
    "telemetry_calibration", "telemetry_calibration_rejected", "serving",
    "live_router_bench", "router_fleet_status", "router_fleet_policy_denied",
)
PRIVATE_LEDGER_MODULES_SQL = ", ".join(f"'{module}'" for module in PRIVATE_LEDGER_MODULES)


def _conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(db_path), timeout=5.0)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA busy_timeout = 5000")
    con.execute("PRAGMA synchronous = NORMAL")
    con.execute("PRAGMA foreign_keys = ON")
    return con


def init_db(db_path: Path = DB_PATH) -> None:
    with _conn(db_path) as con:
        con.execute("PRAGMA journal_mode = WAL")
        con.executescript(
            """
            CREATE TABLE IF NOT EXISTS simulation_runs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                module TEXT NOT NULL,
                hardware_id TEXT NOT NULL,
                request_json TEXT NOT NULL,
                summary_json TEXT NOT NULL,
                passed_kill_criteria INTEGER NOT NULL,
                owner_tenant_id TEXT,
                created_by_subject TEXT
            );
            CREATE TABLE IF NOT EXISTS regime_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id INTEGER NOT NULL,
                ts_offset_s INTEGER NOT NULL,
                from_policy TEXT NOT NULL,
                to_policy TEXT NOT NULL,
                trigger_metric TEXT NOT NULL,
                reason TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS quant_recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                model_family TEXT NOT NULL,
                winner_method TEXT NOT NULL,
                mse_reduction_x REAL NOT NULL,
                eval_gate_status TEXT NOT NULL,
                config_json TEXT NOT NULL,
                owner_tenant_id TEXT,
                created_by_subject TEXT
            );
            CREATE TABLE IF NOT EXISTS edge_builds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                sram_budget_kb REAL NOT NULL,
                peak_sram_kb REAL NOT NULL,
                patch_grid TEXT NOT NULL,
                fits_sram INTEGER NOT NULL,
                schedule_json TEXT NOT NULL,
                owner_tenant_id TEXT,
                created_by_subject TEXT
            );
            CREATE TABLE IF NOT EXISTS cluster_plans (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                model_params_b REAL NOT NULL,
                num_gpus INTEGER NOT NULL,
                dp INTEGER NOT NULL,
                tp INTEGER NOT NULL,
                pp INTEGER NOT NULL,
                zero_stage INTEGER NOT NULL,
                bubble_pct REAL NOT NULL,
                hbm_per_gpu_gb REAL NOT NULL,
                owner_tenant_id TEXT,
                created_by_subject TEXT
            );
            CREATE TABLE IF NOT EXISTS platform_contract_records (
                record_digest TEXT PRIMARY KEY,
                contract_id TEXT NOT NULL,
                contract_type TEXT NOT NULL,
                contract_version TEXT NOT NULL,
                contract_json TEXT NOT NULL,
                parent_ids_json TEXT NOT NULL,
                recorded_at TEXT NOT NULL,
                owner_tenant_id TEXT,
                created_by_subject TEXT
            );
            CREATE TRIGGER IF NOT EXISTS platform_contract_records_no_update
                BEFORE UPDATE ON platform_contract_records
                BEGIN SELECT RAISE(ABORT, 'platform contract records are append-only'); END;
            CREATE TRIGGER IF NOT EXISTS platform_contract_records_no_delete
                BEFORE DELETE ON platform_contract_records
                BEGIN SELECT RAISE(ABORT, 'platform contract records are append-only'); END;
            """
        )
        run_columns = {row["name"] for row in con.execute("PRAGMA table_info(simulation_runs)")}
        if "owner_tenant_id" not in run_columns:
            con.execute("ALTER TABLE simulation_runs ADD COLUMN owner_tenant_id TEXT")
        if "created_by_subject" not in run_columns:
            con.execute("ALTER TABLE simulation_runs ADD COLUMN created_by_subject TEXT")
        con.execute("CREATE INDEX IF NOT EXISTS simulation_runs_owner_module_id ON simulation_runs(owner_tenant_id, module, id)")
        con.execute("""CREATE TRIGGER IF NOT EXISTS simulation_runs_no_update
            BEFORE UPDATE ON simulation_runs BEGIN SELECT RAISE(ABORT, 'simulation run records are append-only'); END""")
        con.execute("""CREATE TRIGGER IF NOT EXISTS simulation_runs_no_delete
            BEFORE DELETE ON simulation_runs BEGIN SELECT RAISE(ABORT, 'simulation run records are append-only'); END""")
        for table in ("quant_recipes", "edge_builds", "cluster_plans"):
            columns = {row["name"] for row in con.execute(f"PRAGMA table_info({table})")}
            if "owner_tenant_id" not in columns:
                con.execute(f"ALTER TABLE {table} ADD COLUMN owner_tenant_id TEXT")
            if "created_by_subject" not in columns:
                con.execute(f"ALTER TABLE {table} ADD COLUMN created_by_subject TEXT")
            con.execute(f"CREATE INDEX IF NOT EXISTS {table}_owner_created ON {table}(owner_tenant_id, created_at)")
            con.execute(f"CREATE INDEX IF NOT EXISTS {table}_owner_id ON {table}(owner_tenant_id, id)")
            con.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_update BEFORE UPDATE ON {table} BEGIN SELECT RAISE(ABORT, '{table} records are append-only'); END")
            con.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_no_delete BEFORE DELETE ON {table} BEGIN SELECT RAISE(ABORT, '{table} records are append-only'); END")
        columns = {row["name"] for row in con.execute("PRAGMA table_info(platform_contract_records)")}
        if "owner_tenant_id" not in columns:
            con.execute("ALTER TABLE platform_contract_records ADD COLUMN owner_tenant_id TEXT")
        if "created_by_subject" not in columns:
            con.execute("ALTER TABLE platform_contract_records ADD COLUMN created_by_subject TEXT")
        con.execute("DROP INDEX IF EXISTS platform_contract_records_by_id")
        con.execute("CREATE INDEX platform_contract_records_by_id ON platform_contract_records(owner_tenant_id, contract_id, recorded_at)")
        con.execute("CREATE INDEX IF NOT EXISTS platform_contract_records_by_parent ON platform_contract_records(owner_tenant_id, contract_type, recorded_at)")


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def append_platform_contracts(
    records: list[tuple[dict[str, Any], list[str]]], *, owner_tenant_id: str,
    created_by_subject: str, db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    """Append validated wire records and their lineage links in one SQLite transaction."""
    appended: list[dict[str, Any]] = []
    with _conn(db_path) as con:
        for contract, parent_ids in records:
            contract_json = json.dumps(contract, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            parent_ids_json = json.dumps(sorted(set(parent_ids)))
            digest = hashlib.sha256(
                f"{owner_tenant_id}\0{contract_json}\0{parent_ids_json}".encode("utf-8")
            ).hexdigest()
            recorded_at = datetime.now(timezone.utc).isoformat()
            con.execute(
                "INSERT OR IGNORE INTO platform_contract_records "
                "(record_digest, contract_id, contract_type, contract_version, contract_json, parent_ids_json, recorded_at, owner_tenant_id, created_by_subject) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (digest, contract["id"], contract["contract_type"], contract["contract_version"],
                 contract_json, parent_ids_json, recorded_at, owner_tenant_id, created_by_subject),
            )
            row = con.execute(
                "SELECT recorded_at FROM platform_contract_records WHERE record_digest = ? AND owner_tenant_id = ?", (digest, owner_tenant_id)
            ).fetchone()
            appended.append({
                "record_digest": digest, "contract_id": contract["id"],
                "contract_type": contract["contract_type"], "recorded_at": row["recorded_at"],
            })
    return appended


def _platform_record_from_row(row: sqlite3.Row) -> dict[str, Any]:
    contract_json = row["contract_json"]
    expected_digest = hashlib.sha256(
        f"{row['owner_tenant_id']}\0{contract_json}\0{row['parent_ids_json']}".encode("utf-8")
    ).hexdigest()
    if expected_digest != row["record_digest"]:
        raise ValueError(f"Platform contract record integrity check failed for {row['contract_id']}")
    return {
        "record_digest": row["record_digest"], "contract_id": row["contract_id"],
        "contract_type": row["contract_type"], "contract_version": row["contract_version"],
        "contract": json.loads(contract_json), "parent_ids": json.loads(row["parent_ids_json"]),
        "recorded_at": row["recorded_at"],
    }


def platform_contract_records(contract_id: str, *, owner_tenant_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT record_digest, contract_id, contract_type, contract_version, contract_json, parent_ids_json, recorded_at, owner_tenant_id "
            "FROM platform_contract_records WHERE contract_id = ? AND owner_tenant_id = ? ORDER BY recorded_at, record_digest",
            (contract_id, owner_tenant_id),
        ).fetchall()
    return [_platform_record_from_row(row) for row in rows]


def platform_contracts_by_parent(
    parent_id: str, contract_type: str, *, owner_tenant_id: str, db_path: Path = DB_PATH
) -> list[dict[str, Any]]:
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT record_digest, contract_id, contract_type, contract_version, contract_json, parent_ids_json, recorded_at, owner_tenant_id "
            "FROM platform_contract_records WHERE contract_type = ? AND owner_tenant_id = ? ORDER BY recorded_at, record_digest",
            (contract_type, owner_tenant_id),
        ).fetchall()
    matching = []
    for row in rows:
        record = _platform_record_from_row(row)
        if parent_id in record["parent_ids"]:
            matching.append(record)
    return matching


def log_simulation_run(
    module: str,
    hardware_id: str,
    request_obj: dict[str, Any],
    summary_obj: dict[str, Any],
    passed_kill: bool,
    events: list[dict[str, Any]] | None = None,
    db_path: Path = DB_PATH,
    owner_tenant_id: str | None = None,
    created_by_subject: str | None = None,
) -> int:
    with _conn(db_path) as con:
        cur = con.execute(
            "INSERT INTO simulation_runs (created_at, module, hardware_id, request_json, summary_json, passed_kill_criteria, owner_tenant_id, created_by_subject) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), module, hardware_id, json.dumps(request_obj), json.dumps(summary_obj), int(passed_kill), owner_tenant_id, created_by_subject),
        )
        run_id = int(cur.lastrowid)
        if events:
            con.executemany(
                "INSERT INTO regime_events (run_id, ts_offset_s, from_policy, to_policy, trigger_metric, reason) VALUES (?, ?, ?, ?, ?, ?)",
                [(run_id, e["ts_offset_s"], e["from_policy"], e["to_policy"], e["trigger_metric"], e["reason"]) for e in events],
            )
        return run_id


def log_quant_recipe(model_family: str, winner: str, mse_red: float, gate: str, cfg: dict[str, Any], *, owner_tenant_id: str, created_by_subject: str, db_path: Path = DB_PATH) -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO quant_recipes (created_at, model_family, winner_method, mse_reduction_x, eval_gate_status, config_json, owner_tenant_id, created_by_subject) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), model_family, winner, mse_red, gate, json.dumps(cfg), owner_tenant_id, created_by_subject),
        )


def log_edge_build(sram_budget: float, peak_sram: float, patch_grid: str, fits: bool, schedule: dict[str, Any], *, owner_tenant_id: str, created_by_subject: str, db_path: Path = DB_PATH) -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO edge_builds (created_at, sram_budget_kb, peak_sram_kb, patch_grid, fits_sram, schedule_json, owner_tenant_id, created_by_subject) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), sram_budget, peak_sram, patch_grid, int(fits), json.dumps(schedule), owner_tenant_id, created_by_subject),
        )


def log_cluster_plan(params_b: float, num_gpus: int, dp: int, tp: int, pp: int, zero_stage: int, bubble_pct: float, hbm_gb: float, *, owner_tenant_id: str, created_by_subject: str, db_path: Path = DB_PATH) -> None:
    with _conn(db_path) as con:
        con.execute(
            "INSERT INTO cluster_plans (created_at, model_params_b, num_gpus, dp, tp, pp, zero_stage, bubble_pct, hbm_per_gpu_gb, owner_tenant_id, created_by_subject) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (_now(), params_b, num_gpus, dp, tp, pp, zero_stage, bubble_pct, hbm_gb, owner_tenant_id, created_by_subject),
        )


def query_planner_history(
    table: str, *, owner_tenant_id: str, limit: int = 25,
    before_id: int | None = None, db_path: Path = DB_PATH,
) -> dict[str, Any]:
    """Read bounded, tenant-owned planner rows in stable newest-ID-first order."""
    columns = {
        "quant_recipes": ("model_family", "winner_method", "mse_reduction_x", "eval_gate_status", "config_json"),
        "edge_builds": ("sram_budget_kb", "peak_sram_kb", "patch_grid", "fits_sram", "schedule_json"),
        "cluster_plans": ("model_params_b", "num_gpus", "dp", "tp", "pp", "zero_stage", "bubble_pct", "hbm_per_gpu_gb"),
    }
    if table not in columns:
        raise ValueError("Unsupported planner history table")
    selected = ", ".join(("id", "created_at", "owner_tenant_id", "created_by_subject", *columns[table]))
    clauses = ["owner_tenant_id = ?", "created_by_subject IS NOT NULL"]
    params: list[Any] = [owner_tenant_id]
    if before_id is not None:
        clauses.append("id < ?")
        params.append(before_id)
    params.append(limit + 1)
    with _conn(db_path) as con:
        rows = con.execute(
            f"SELECT {selected} FROM {table} WHERE {' AND '.join(clauses)} ORDER BY id DESC LIMIT ?",
            params,
        ).fetchall()
    has_more = len(rows) > limit
    rows = rows[:limit]
    records = []
    for row in rows:
        record = dict(row)
        for json_column in ("config_json", "schedule_json"):
            if json_column in record:
                record[json_column.removesuffix("_json")] = json.loads(record.pop(json_column))
        if "fits_sram" in record:
            record["fits_sram"] = bool(record["fits_sram"])
        records.append(record)
    return {
        "records": records,
        "next_before_id": records[-1]["id"] if has_more and records else None,
    }


def recent_runs(limit: int = 20, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    return query_runs(limit=limit, db_path=db_path)


def query_runs(
    *,
    limit: int = 30,
    module: str | None = None,
    hardware_id: str | None = None,
    passed_only: bool = False,
    owner_tenant_id: str | None = None,
    db_path: Path = DB_PATH,
) -> list[dict[str, Any]]:
    clauses: list[str] = []
    params: list[Any] = []
    clauses.append(f"(owner_tenant_id = ? OR (owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL})))" if owner_tenant_id else f"(owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL}))")
    if owner_tenant_id:
        params.append(owner_tenant_id)
    if module:
        clauses.append("module = ?")
        params.append(module)
    if hardware_id:
        clauses.append("hardware_id = ?")
        params.append(hardware_id)
    if passed_only:
        clauses.append("passed_kill_criteria = 1")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    params.append(max(1, min(200, limit)))
    with _conn(db_path) as con:
        rows = con.execute(
            f"SELECT id, created_at, module, hardware_id, request_json, summary_json, passed_kill_criteria, owner_tenant_id, created_by_subject "
            f"FROM simulation_runs {where} ORDER BY id DESC LIMIT ?",
            params,
        ).fetchall()
        return [
            {
                "id": r["id"],
                "created_at": r["created_at"],
                "module": r["module"],
                "hardware_id": r["hardware_id"],
                "request": json.loads(r["request_json"]),
                "summary": json.loads(r["summary_json"]),
                "passed_kill_criteria": bool(r["passed_kill_criteria"]),
                "owner_tenant_id": r["owner_tenant_id"],
                "created_by_subject": r["created_by_subject"],
            }
            for r in rows
        ]


def latest_runs_by_hardware(*, module: str, owner_tenant_id: str | None = None, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    """Return the newest row for each hardware ID without a global history limit."""
    with _conn(db_path) as con:
        rows = con.execute(
            "SELECT r.id, r.created_at, r.module, r.hardware_id, r.request_json, r.summary_json, r.passed_kill_criteria, r.owner_tenant_id, r.created_by_subject "
            "FROM simulation_runs AS r JOIN ("
            "SELECT hardware_id, MAX(id) AS id FROM simulation_runs WHERE module = ? AND owner_tenant_id = ? GROUP BY hardware_id"
            ") AS latest ON r.id = latest.id ORDER BY r.id DESC",
            (module, owner_tenant_id),
        ).fetchall()
        return [
            {
                "id": row["id"],
                "created_at": row["created_at"],
                "module": row["module"],
                "hardware_id": row["hardware_id"],
                "request": json.loads(row["request_json"]),
                "summary": json.loads(row["summary_json"]),
                "passed_kill_criteria": bool(row["passed_kill_criteria"]),
                "owner_tenant_id": row["owner_tenant_id"],
                "created_by_subject": row["created_by_subject"],
            }
            for row in rows
        ]


def get_run_by_id(run_id: int, db_path: Path = DB_PATH, owner_tenant_id: str | None = None) -> dict[str, Any] | None:
    owner_clause = f"owner_tenant_id = ? OR (owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL}))" if owner_tenant_id else f"owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL})"
    params = (run_id, owner_tenant_id) if owner_tenant_id else (run_id,)
    with _conn(db_path) as con:
        r = con.execute(
            "SELECT id, created_at, module, hardware_id, request_json, summary_json, passed_kill_criteria, owner_tenant_id, created_by_subject "
            f"FROM simulation_runs WHERE id = ? AND ({owner_clause})",
            params,
        ).fetchone()
        if r is None:
            return None
        return {
            "id": r["id"],
            "created_at": r["created_at"],
            "module": r["module"],
            "hardware_id": r["hardware_id"],
            "request": json.loads(r["request_json"]),
            "summary": json.loads(r["summary_json"]),
            "passed_kill_criteria": bool(r["passed_kill_criteria"]),
            "owner_tenant_id": r["owner_tenant_id"],
            "created_by_subject": r["created_by_subject"],
        }


def ledger_stats(db_path: Path = DB_PATH, owner_tenant_id: str | None = None) -> dict[str, Any]:
    owner_clause = f"owner_tenant_id = ? OR (owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL}))" if owner_tenant_id else f"owner_tenant_id IS NULL AND module NOT IN ({PRIVATE_LEDGER_MODULES_SQL})"
    params = (owner_tenant_id,) if owner_tenant_id else ()
    with _conn(db_path) as con:
        total = int(con.execute(f"SELECT COUNT(*) FROM simulation_runs WHERE ({owner_clause})", params).fetchone()[0])
        passed = int(con.execute(f"SELECT COUNT(*) FROM simulation_runs WHERE passed_kill_criteria = 1 AND ({owner_clause})", params).fetchone()[0])
        by_mod_rows = con.execute(f"SELECT module, COUNT(*) AS c FROM simulation_runs WHERE ({owner_clause}) GROUP BY module", params).fetchall()
        by_hw_rows = con.execute(f"SELECT hardware_id, COUNT(*) AS c FROM simulation_runs WHERE ({owner_clause}) GROUP BY hardware_id", params).fetchall()
        return {
            "total_runs": total,
            "passed_runs": passed,
            "pass_rate_pct": round((passed / total) * 100.0, 1) if total > 0 else 0.0,
            "by_module": {r["module"]: int(r["c"]) for r in by_mod_rows},
            "by_hardware": {r["hardware_id"]: int(r["c"]) for r in by_hw_rows},
        }


def db_health_check(db_path: Path = DB_PATH) -> dict[str, Any]:
    """Verify SQLite connectivity, WAL journal mode, and core append-only tables."""
    with _conn(db_path) as con:
        journal_mode = str(con.execute("PRAGMA journal_mode").fetchone()[0]).lower()
        run_count = int(con.execute("SELECT COUNT(*) FROM simulation_runs").fetchone()[0])
        contract_count = int(con.execute("SELECT COUNT(*) FROM platform_contract_records").fetchone()[0])
        return {
            "database": "ok",
            "journal_mode": journal_mode,
            "simulation_runs_count": run_count,
            "platform_contract_records_count": contract_count,
        }


