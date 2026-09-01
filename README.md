# visualize-model-internals

Turn PyTorch model architecture, real traces, intermediate tensors, multimodal alignment, predictions, and experiment results into an offline interactive research explainer.

The repository contains a Codex Skill under `skill/visualize-model-internals`. The Skill keeps model repositories read-only, labels every visual by evidence type, and separates website generation from optional model execution.

## Install

Copy `skill/visualize-model-internals` into your Codex skills directory, or install this repository through your normal Codex skill workflow. Restart or refresh Codex so the Skill is discovered.

## Use

```text
使用 $visualize-model-internals 分析当前模型项目，并生成基于真实证据的交互式内部过程解释网站。
```

For an existing visualization bundle:

```powershell
python skill/visualize-model-internals/scripts/modelviz.py build --bundle examples/eventclip-lite --output output/eventclip-lite/index.html --strict
```

This single command validates hashes, schemas, evidence values and traces, renders the offline page, then checks that it contains no external resources or network APIs.

## Commands

- `doctor`: report core and real-trace readiness.
- `inspect`: scan a repository read-only and emit a capability matrix.
- `init-adapter`: create an inert adapter draft outside the source repository.
- `normalize-results`: convert JSON/CSV results to the experiment long table.
- `trace`: run an explicitly authorized one-sample real trace with forward-equivalence gates.
- `seal`: recompute bundle file hashes and evidence coverage.
- `validate`: check paths, hashes, tensors, traces and experiment rows.
- `render`: generate a self-contained HTML page.
- `verify`: statically check the generated page for offline safety.
- `build`: validate, render and verify in one step.

## Evidence model

- `measured`: directly produced by a real model or experiment.
- `derived`: mathematically transformed from measured data.
- `schematic`: explanatory structure or synthetic fixture.
- `unavailable`: explicitly missing; never fabricated.

## Requirements

Core inspection, validation, and rendering use Python 3.8+ standard library. Real PyTorch tracing requires the target project's own PyTorch and NumPy environment. Browser screenshots are optional and use an existing Playwright/Chromium installation.

## Examples

- `minimal-bundle`: architecture and experiment results only.
- `eventclip-lite`: redacted multimodal/adapter example with measured aggregate results and schematic trace values.
- `vit-classifier`: ordinary ViT example without text or adapter sections.

`tests/fixtures/tiny_vit` contains a deterministic PyTorch TinyViT and reviewed adapter for exercising real hooks, attention extraction and the official-vs-traced forward gate. Its integration test runs automatically when PyTorch is available and otherwise skips explicitly.

## Develop and verify

```powershell
python -m unittest discover -s tests -v
python <skill-creator-path>\scripts\quick_validate.py skill\visualize-model-internals
```

Browser acceptance additionally checks 1440×900 light/dark layouts and a 390px narrow layout with Chromium. Generated `output/` files and QA screenshots are intentionally ignored by Git.

No model weights, raw datasets, credentials, remote server details, or proprietary source code are included.
