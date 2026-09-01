# PyTorch adapter contract

Create adapters outside the source repository. An adapter must define:

```python
def describe_project(): ...
def describe_stages(): ...
def load_model(context): ...
def load_sample(sample_ref): ...
def run_official(model, sample): ...
def run_traced(model, sample, recorder): ...
```

## Requirements

- `describe_project()` returns project name, task, language, module paths to hook, and optional class names.
- `describe_stages()` returns ordered stage objects with stable IDs, labels, descriptions, module paths, and evidence.
- `load_model()` loads an inference-ready model without training or downloads.
- `load_sample()` returns one deterministic sample and metadata.
- `run_official()` returns logits or an output that contains logits.
- `run_traced()` executes the same mathematical forward while the recorder is active.
- Never call optimizer steps, backward, dataset downloads, or training entrypoints.
- Use `model.eval()` and `torch.no_grad()` unless gradient explanations were explicitly requested.
- Remove all hooks in `finally` blocks.
- Start with one sample. Compare official and traced outputs before batch tracing.

The generated template is intentionally incomplete. Do not execute it while any `TODO` or `NotImplementedError` remains.

