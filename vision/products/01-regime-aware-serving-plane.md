# Product 01 (Flagship Wedge): Regime-Aware Inference & Agent Serving Plane

- **Colliding Fundamental Limits:** `waiting_or_movement × incentive_or_proxy_gap`
- **current leading Paper Stack:** PagedAttention, RadixAttention, DuoAttention, LServe, DistServe (PD), EAGLE-3, DFlash, AWQ/QServe

## 1. The First-Principles Bottleneck

Static serving flags fail across real diurnal traffic: speculative decoding speeds up single-user decode 1.5×–4× but drops to 0.5×–0.6× at concurrency >= 32 (compute saturation), and PD disaggregation adds past-word note-network overhead below high RPS.

## 2. North-Star System Architecture & Wedge

A closed-loop serving control plane sitting above vLLM/SGLang/TensorRT-LLM that measures live batch arithmetic intensity, prefix-cache hit rate, and P99 TTFT/TPOT every 100 ms—automatically toggling MTP/EAGLE-3 speculation, routing shared-prefix agent loops to warm past-word note nodes, compressing streaming heads via DuoAttention/LServe, and shifting GPU pool ratios between Prefill and Decode.

## 3. Two-Week Prototype

Instrument a 2-node SGLang/vLLM harness on mixed chat + coding-agent traces (concurrency 1–64, 4k–32k prompts) comparing static FP8 vs. static PD+EAGLE-3 vs. live regime-switching controller; measure P99 TTFT, P99 TPOT, and SLO-compliant goodput per GPU-hour.

## 4. Falsification Threshold

Kill if regime switching adds >15 ms scheduling/past-word note-migration overhead or fails to beat the best static configuration by >=20% goodput/$ across realistic traffic swings.
