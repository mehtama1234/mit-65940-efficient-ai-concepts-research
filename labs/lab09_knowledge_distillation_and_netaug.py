#!/usr/bin/env python3
"""Lab 09: Temperature-Scaled Dark Knowledge Entropy & NetAug Zero-Test-Overhead (Zero-GPU)."""
from __future__ import annotations

import math


def _softmax(logits: list[float], temp: float) -> list[float]:
    scaled = [z / temp for z in logits]
    m = max(scaled)
    exps = [math.exp(z - m) for z in scaled]
    s = sum(exps)
    return [e / s for e in exps]


def _entropy_bits(probs: list[float]) -> float:
    return -sum(p * math.log2(max(p, 1e-12)) for p in probs)


def simulate() -> dict:
    # Teacher logits: true class (hawk)=8.0, close cousin (falcon)=5.5, eagle=4.0, penguin=-2.0, duck=-3.0
    logits = [8.0, 5.5, 4.0, -2.0, -3.0]
    p_t1 = _softmax(logits, 1.0)
    p_t4 = _softmax(logits, 4.0)
    ent_hard = 0.0
    ent_t1 = round(_entropy_bits(p_t1), 3)
    ent_t4 = round(_entropy_bits(p_t4), 3)
    # Near-miss cousin mass (falcon + eagle) exposed to student
    cousin_t1_pct = round(100.0 * (p_t1[1] + p_t1[2]), 2)
    cousin_t4_pct = round(100.0 * (p_t4[1] + p_t4[2]), 2)
    return {
        "lab_id": "lab09_knowledge_distillation_and_netaug",
        "topic": "Knowledge Distillation, Self-Distillation & NetAug Capacity Transfer",
        "fundamental_limit": "sample_support",
        "metrics": {
            "hard_label_entropy_bits": ent_hard,
            "teacher_t1_entropy_bits": ent_t1,
            "teacher_t4_entropy_bits": ent_t4,
            "near_miss_cousin_mass_t1_pct": cousin_t1_pct,
            "near_miss_cousin_mass_t4_pct": cousin_t4_pct,
            "netaug_test_time_flop_overhead_pct": 0.0,
        },
        "takeaway": f"Raising teacher temperature T=1 -> T=4 lifts dark-knowledge entropy from {ent_t1} to {ent_t4} bits (exposing {cousin_t4_pct}% near-miss cousin signal vs 0% in hard labels), while NetAug adds 0.0% test-time FLOPs.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
