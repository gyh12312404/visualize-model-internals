"""Generated project adapter template for visualize-model-internals.

Keep this file outside the source repository. Replace every TODO before running.
"""

from pathlib import Path

REPOSITORY = Path(r"__REPOSITORY__")


def describe_project():
    return {
        "name": REPOSITORY.name,
        "task": "TODO: classification or multimodal-alignment",
        "language": "zh-CN",
        "module_paths": ["TODO: exact named_modules() path"],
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
    raise NotImplementedError("TODO: run the mathematically equivalent forward while hooks are active")


# Optional: return JSON-serializable layer/attention/vector/alignment views.
# Every item must carry measured, derived, schematic, or unavailable evidence.
def build_visualizations(model, recorder, sample, traced_output):
    return {}
