"""Loads verified papers, MML packets, Zero-GPU lab results, and North-Star product blueprints from the repo."""
from __future__ import annotations

import json
from typing import Any

from app.config import REPO_ROOT


def load_knowledge_graph() -> dict[str, Any]:
    papers_path = REPO_ROOT / "papers" / "paper-registry.json"
    papers = json.loads(papers_path.read_text(encoding="utf-8")).get("papers", []) if papers_path.is_file() else []

    mml_packets = []
    mml_dir = REPO_ROOT / "mml"
    if mml_dir.is_dir():
        for p in sorted(mml_dir.glob("*.json")):
            data = json.loads(p.read_text(encoding="utf-8"))
            mml_packets.append({
                "slug": p.stem,
                "id": data.get("id"),
                "title": data.get("title"),
                "question_and_purpose": data.get("question_and_purpose"),
                "layer_1_plain_answer": data.get("layer_1_plain_answer"),
                "fundamental_limit": data.get("why_ladder", {}).get("fundamental_limit"),
                "disproof_test": data.get("why_ladder", {}).get("disproof_test"),
                "transfer": data.get("transfer", {}),
                "rubric": data.get("rubric", {}),
            })

    labs_path = REPO_ROOT / "data" / "exports" / "lab-verification-results.json"
    labs = json.loads(labs_path.read_text(encoding="utf-8")).get("labs", []) if labs_path.is_file() else []

    products = []
    prod_dir = REPO_ROOT / "vision" / "products"
    if prod_dir.is_dir():
        for p in sorted(prod_dir.glob("*.md")):
            lines = p.read_text(encoding="utf-8").splitlines()
            title = lines[0].lstrip("# ").strip() if lines else p.stem
            products.append({"slug": p.stem, "title": title, "path": f"vision/products/{p.name}"})

    return {
        "telemetry_mode": "simulated_physics_kernel",
        "claims_allowed": False,
        "counts": {
            "papers": len(papers),
            "mml_packets": len(mml_packets),
            "labs": len(labs),
            "products": len(products),
        },
        "papers": papers,
        "mml_packets": mml_packets,
        "labs": labs,
        "products": products,
    }
