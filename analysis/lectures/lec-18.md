# Lecture 18: Diffusion Models (Part II): Sparse Video & W4A4 Quantization

- **Course:** MIT 6.5940 — TinyML and Efficient AI Computing (Fall 2026)
- **Theme:** `efficient_generative_ai_llms_vits_diffusion`
- **Linked Why-Ladder Packets:** [`efficient-vit-and-diffusion-acceleration`](../why-ladder/efficient-vit-and-diffusion-acceleration.md)
- **Official Video:** https://www.youtube.com/watch?v=211AhMi_Yds
- **Pinned Slide Text:** `raw-material/slides/text/lec-18.txt` (83 slides, SHA-256 `69c96fc591c43bed…`)
- **Review Status:** `draft_awaiting_meaning_review` (`claims_allowed: false`)

## First-Principles Focus

Sparse VideoGen for video diffusion acceleration, Radial Attention for long video generation, W4A4 quantization (SVDQuant) with outlier smoothing/low-rank branches, and progressive residual quantization.

## Inspected Slide Milestones

- Diffusion Model
- Two sparse patterns: spatial and temporal
- Faster and sharper than prior methods
- Similar tokens attend to one another
- Permutation is the source of gains
- Radial Attention mask: decaying diagonal width w.r.t frame distance
- Radial Attention can be seamlessly integrated into style LoRA
- Aggregate outliers with smoothing
- End-to-end efficiency evaluation
- Our DeltaQuant: leverage spatiotemporal similarities!
- Raw KV-cache resists low-bit quantization
- Big error cuts, tiny latency cost

## Next Step

Read the linked 5-Rung Why-Ladder + MML plain-language packets above for the everyday intuition, fundamental limit, analogy boundary, and falsification test.
