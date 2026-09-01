# Model and algorithm adapter contract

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

- `describe_project()` returns name, kind, task, framework, language, optional PyTorch module paths, and optional output/class names.
- `describe_stages()` returns ordered stage objects with stable IDs, labels, descriptions, module paths, and evidence.
- `load_model()` loads an inference-ready model, algorithm object, configuration, or callable without training or downloads.
- `load_sample()` returns one deterministic sample and metadata.
- `run_official()` returns the official numeric output, score vector, or result object.
- `run_traced()` executes the same process while exposing internal state. PyTorch projects may use hooks; generic Python algorithms call `recorder.record("stage.key", value)` at meaningful boundaries.
- Never call optimizer steps, backward, dataset downloads, or training entrypoints.
- For PyTorch use `model.eval()` and `torch.no_grad()` unless gradient explanations were explicitly requested.
- Remove all hooks in `finally` blocks.
- Start with one sample. Compare official and traced outputs before batch tracing.

For loops and search/optimization algorithms, record only bounded snapshots: initialization, representative iterations, decisions, convergence/termination, and final state. Do not dump every iteration when it would create an unreadable or huge bundle.

The generated template is intentionally incomplete. Do not execute it while any `TODO` or `NotImplementedError` remains.
