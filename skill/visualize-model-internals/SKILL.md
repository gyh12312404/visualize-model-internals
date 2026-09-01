---
name: visualize-model-internals
description: Inspect PyTorch, Transformer, ViT, CLIP, dual-encoder, and adapter projects and turn architecture evidence, model traces, intermediate tensors, attention, multimodal alignment, logits, predictions, and experiment results into an offline interactive explanation site. Use when users ask to visualize or explain model internals, trace a sample through a neural network, compare reproduced results with a paper, build a beginner-friendly research dashboard, generate a model architecture explainer, or create a verifiable visualization bundle from code, checkpoints, samples, JSON, CSV, logs, or existing tensors.
---

# Visualize Model Internals

Build evidence-grounded model explainers. Keep source repositories read-only; write adapters, traces, bundles, and sites to a separate output directory.

## Workflow

1. Inspect inputs before proposing execution.
   - Run `python scripts/modelviz.py doctor` once per environment.
   - Run `python scripts/modelviz.py inspect --repo <repo> --output <inspection.json>`.
   - Classify the job as `architecture-only`, `results-only`, `bundle-render`, `assisted-trace`, or `full-explainer`.
2. Read only the references needed for the chosen path.
   - Always read `references/evidence-and-teaching.md`.
   - Read `references/bundle-contract.md` before creating or changing a bundle.
   - Read `references/adapter-contract.md` before tracing a model.
   - Read `references/web-contract.md` before rendering or reviewing a site.
3. Prefer existing evidence.
   - Normalize existing JSON/CSV/log results before attempting model execution.
   - Render an existing valid bundle directly.
   - Never rerun training to obtain visualization data.
4. For real traces, generate an adapter outside the source repository:
   `python scripts/modelviz.py init-adapter --repo <repo> --output <adapter.py>`.
   Review every TODO, hook path, model load, sample load, and forward call. Never execute an incomplete adapter.
5. Require explicit user authorization before any model execution. Then run one smoke sample first:
   `python scripts/modelviz.py trace --adapter <adapter.py> --sample-ref <sample> --output <bundle> --allow-execute`.
   Do not expand the run unless forward equivalence and tensor validation pass.
6. Validate, render, and statically verify in one command:
   `python scripts/modelviz.py build --bundle <bundle> --output <site>/index.html --strict`.
   Use the separate `validate`, `render`, and `verify` commands only when debugging a failed stage.
8. Open the real page and inspect light, dark, 1024px, 736px, and 360px layouts. Do not claim visual acceptance from static checks alone.

## Evidence rules

- Mark every value or visual as `measured`, `derived`, `schematic`, or `unavailable`.
- Preserve source paths, configuration/checkpoint/input hashes, tensor shapes, dtypes, and generation versions.
- Never invent missing tensors, heatmaps, paper values, or code relationships.
- Treat PCA/t-SNE/UMAP and normalized heatmaps as derived views, not raw model space.
- Do not describe attention as causal explanation. If faithfulness was not measured, say so.
- If a gradient is absent or zero, display that fact; do not synthesize a plausible map.
- Distinguish paper/reference values, individual seeds, reproduced means, and uncertainty.
- State the validated scope. A passing subset is not a full-paper reproduction.

## Mode behavior

- `architecture-only`: explain proven code flow; omit tensor and prediction panels.
- `results-only`: normalize result records and render comparisons; omit model-trace panels.
- `bundle-render`: validate and render without touching the model repository.
- `assisted-trace`: create and review a project adapter; require authorization before execution.
- `full-explainer`: combine architecture, traces, alignment, predictions, faithfulness, and experiments.

Hide unsupported sections rather than showing empty decorative panels. Follow the request language; default to Chinese when the user writes Chinese.

## Safety and acceptance gates

- Never train, download weights, alter experiment configs, or patch the source repository unless separately requested.
- Reject path escapes, missing hashed files, non-finite tensors, zero-sized dimensions, or schema mismatches.
- When official and traced forwards exist, require max absolute difference `<= 1e-4` by default.
- When attention is declared row-normalized, require row-sum error `<= 1e-4`.
- Ensure hooks are removed after each run and detached tensors do not retain GPU graphs.
- Preserve failed samples and diagnostics.
- Require a one-sample smoke PASS before batch tracing.
- Deliver a self-contained local site with no external requests.

## Output

Return:

- chosen mode and capability matrix;
- bundle and site paths;
- validation/verification summaries;
- measured/derived/schematic/unavailable coverage;
- unresolved limitations and the exact additional evidence needed.
