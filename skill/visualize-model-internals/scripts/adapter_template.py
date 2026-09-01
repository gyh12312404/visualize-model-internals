"""Generated model/algorithm adapter template for visualize-model-internals.

Keep this file outside the source repository. Replace every TODO before running.
"""

from pathlib import Path

REPOSITORY = Path(r"__REPOSITORY__")


def describe_project():
    return {
        "name": REPOSITORY.name,
        "kind": "TODO: model, algorithm, pipeline, or hybrid",
        "task": "TODO: describe the input-to-output problem",
        "framework": "TODO: pytorch, python, sklearn, opencv, or other",
        "language": "zh-CN",
        # For PyTorch hooks, list exact named_modules() paths. For a generic
        # algorithm, leave this empty and call recorder.record(name, value)
        # inside run_traced().
        "module_paths": [],
        "class_names": [],
    }


def describe_stages():
    return [
        {
            "id": "TODO-stage",
            "label": "TODO stage label",
            "description": "TODO explain input, operation, and output",
            "module_path": "TODO: exact named_modules() path",
            "evidence": "measured",
        }
    ]


def load_model(context):
    raise NotImplementedError("TODO: load an inference-ready model without downloads or training")


def load_sample(sample_ref):
    raise NotImplementedError("TODO: load one deterministic sample and return sample plus metadata")


def run_official(model, sample):
    raise NotImplementedError("TODO: call the repository's official inference path")


def run_traced(model, sample, recorder):
    # Generic algorithms can expose internal values explicitly, for example:
    # recorder.record("iteration-1.distances", distances)
    raise NotImplementedError("TODO: run the equivalent process and expose truthful intermediate values")


# Optional: return JSON-serializable layer/attention/vector/alignment views.
# Every item must carry measured, derived, schematic, or unavailable evidence.
def build_visualizations(model, recorder, sample, traced_output):
    return {}
