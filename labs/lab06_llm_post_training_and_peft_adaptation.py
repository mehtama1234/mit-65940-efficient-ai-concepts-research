#!/usr/bin/env python3
"""Lab 06: Full Fine-Tuning vs LoRA vs QLoRA Training Memory on a 32B LLM (Zero-GPU)."""
from __future__ import annotations


def simulate() -> dict:
    params_b = 32.0
    # Full fine-tuning (FP16 weights 2B + FP16 grads 2B + FP32 master/Adam m,v 12B = 16 bytes/param)
    full_ft_gb = params_b * 16.0
    # LoRA (rank=16 across attention+MLP ~0.5% trainable params; FP16 frozen base 2B/param + 16B/trainable)
    lora_trainable_frac = 0.005
    lora_gb = params_b * 2.0 + (params_b * lora_trainable_frac) * 16.0
    # QLoRA (4-bit NF4 frozen base ~0.55B/param including double-quant scales + 16B/trainable)
    qlora_gb = params_b * 0.55 + (params_b * lora_trainable_frac) * 16.0
    return {
        "lab_id": "lab06_llm_post_training_and_peft_adaptation",
        "topic": "Memory-Efficient LLM Post-Training, LoRA/QLoRA & Multimodal Alignment",
        "fundamental_limit": "sample_support",
        "metrics": {
            "model_params_billions": params_b,
            "full_finetune_memory_gb": round(full_ft_gb, 1),
            "lora_fp16_memory_gb": round(lora_gb, 1),
            "qlora_4bit_memory_gb": round(qlora_gb, 1),
            "qlora_memory_reduction_x": round(full_ft_gb / qlora_gb, 2),
            "fits_single_48gb_gpu_with_qlora": qlora_gb < 48.0,
        },
        "takeaway": f"Full fine-tuning a 32B LLM requires ~{round(full_ft_gb,1)} GB of state, whereas QLoRA compresses static+adapter state {round(full_ft_gb / qlora_gb, 1)}x to {round(qlora_gb,1)} GB, fitting on a single 48 GB GPU.",
    }


if __name__ == "__main__":
    import json
    print(json.dumps(simulate(), indent=2))
