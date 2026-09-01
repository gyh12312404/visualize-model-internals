---
name: visualize-model-internals
description: Inspect and visualize the internal data flow of neural models, classical algorithms, iterative solvers, search routines, multimodal systems, and data-processing pipelines. Use when users want to understand how an input becomes an output, inspect intermediate tensors or algorithm states, explain architecture and execution steps, compare configurations or experiments, locate shape/numeric/branch problems, plan targeted optimization or fine-tuning, or generate an evidence-labeled offline interactive explainer from papers, pseudocode, source code, checkpoints, samples, logs, JSON/CSV results, or existing traces. First-class real tracing supports Python and PyTorch; other frameworks can use normalized bundles or project adapters.
---

# Visualize Model Internals

Build an evidence-grounded internal-process explainer for a model, algorithm, or pipeline. Treat each use as an iteration: generate the smallest truthful version, let the user inspect it, then refine the question and evidence.

## Start from the user's question

1. Identify one concrete input→output question, learning goal, suspected bug, optimization target, or comparison.
2. Do not demand every material up front. Inventory what exists and state what each missing item prevents.
3. Read `references/use-cases-and-materials.md` to classify readiness from level 0 to D.
4. Run `python scripts/modelviz.py doctor` and `python scripts/modelviz.py inspect --repo <repo> --output <inspection.json>` when a repository is present.
5. Tell the user the chosen mode, current readiness, and one recommended next question. Invite correction throughout the build.

## Select a path

- `architecture-only`: paper, pseudocode, README, or code; generate structure and explicitly schematic explanations.
- `results-only`: result tables/logs; compare configurations without inventing internal traces.
- `bundle-render`: validate and render an existing normalized bundle.
- `assisted-trace`: create a reviewed adapter and run one authorized deterministic case.
- `full-explainer`: combine architecture, real stages, intermediate state, results, and optional validation/perturbation.

Read `references/evidence-and-teaching.md` for every path and `references/bundle-contract.md` before creating a bundle.

## Build the global structure first

1. Establish truthful nodes, branches, loops, decisions, and inputs/outputs from code, configuration, paper, or explicit schematic assumptions.
2. Put the global diagram at the start of the website.
3. If Archify is available, read `references/archify-integration.md`, then use the Archify Skill and its showcase validation/delivery workflow. Embed the delivered HTML through `manifest.architecture_diagram`.
4. If Archify is unavailable, keep the built-in evidence-node diagram. Optionally generate a draft with:
   `python scripts/modelviz.py archify-spec --bundle <bundle> --output <architecture.archify.json>`.
5. Never let diagram polish imply evidence that the source material does not establish.

## Trace real internal state

Read `references/adapter-contract.md`. Generate an adapter outside the source repository:

`python scripts/modelviz.py init-adapter --repo <repo> --output <adapter.py>`

- For PyTorch, configure exact `named_modules()` hook paths.
- For generic Python algorithms, leave module paths empty and call `recorder.record(name, value)` at meaningful stages, decisions, or representative iterations.
- Keep source repositories read-only. Do not train, download weights, or change configs unless separately requested.
- Require explicit authorization before execution.
- Run one smoke case first and require official/traced output difference `<= 1e-4` when numeric equivalence applies.
- Preserve failed cases and diagnostics. Do not scale up after a failed smoke test.

## Explain each stage

For every layer, step, branch, or iteration answer:

1. What enters, including type and shape/state.
2. What operation occurs in plain language.
3. What leaves and what changed.
4. What the visual encodes.
5. What cannot be concluded.

Use `measured`, `derived`, `schematic`, or `unavailable` on every displayed fact. Attention, saliency, queue priority, feature magnitude, or execution time is not automatically causal importance.

## Build and review

Run:

`python scripts/modelviz.py build --bundle <bundle> --output <site>/index.html --strict`

Read `references/web-contract.md`. Open the real page and inspect Archify embedding, light/dark themes, 1024px, 736px, and 360px layouts, controls, console errors, and hidden unsupported sections.

## Return and iterate

Return:

- the selected learning/debugging question;
- readiness and material matrix;
- site and bundle paths;
- validation and evidence coverage;
- what is truly measured versus illustrative;
- the single most useful material or question for the next iteration.

Do not present the first website as permanently finished. Use feedback to revise terminology, stage granularity, samples, comparisons, or instrumentation without weakening evidence gates.
