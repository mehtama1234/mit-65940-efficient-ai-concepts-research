# Platform Roadmap & Sequencing (Now / Next / Horizon)

Mapped directly to `frontier-signal-atlas` maturity tags (`deploying`, `inflecting`, `bottlenecked`, `emerging`):

| Horizon | Maturity | Focus Products & Capabilities | Key Papers / Mechanisms | Primary Risk / Kill Signal |
| :--- | :--- | :--- | :--- | :--- |
| **Now (0–6 mo)** | `deploying` | **Product 1 (Regime-Aware Serving)** + **Product 2 (Precision/Outlier Compiler)** | PagedAttention, Radix/Prefix Sharing, AWQ, SmoothQuant, QServe, DistServe PD, MTP/EAGLE-3, QLoRA | Static cloud serving engines (vLLM/SGLang/Dynamo) absorbing auto-switching natively before wedge adoption. |
| **Next (6–18 mo)** | `inflecting` | **Product 4 (Real-Time Visual/Video Engine)** + **Long-Context LServe** + **FP8/MoE Autopilot** | DC-AE 32×, SANA, Sparse VideoGen, Radial Attention, SVDQuant W4A4, DuoAttention/LServe, DeepEP, Block-FP8 | Quality regression on dense text/video coherence or reasoning under aggressive KV/latent compression. |
| **Horizon (18–36 mo)** | `emerging` / `bottlenecked` | **Product 3 (Edge/Robotics TinyForge)** + **Native NVFP4 Training** + **Hardware Co-Design (NAAS)** | OFA, TinyNAS, MCUNetV2, TinyEngine, NAAS, NVFP4 16-element microscaling, 2:4 Sparse MMA | Silicon fragmentation across edge NPUs and native FP4 training instability at trillion-token scale. |
