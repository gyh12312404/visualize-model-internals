"""Reviewed adapter for the local TinyViT trace fixture; performs no downloads."""

import torch
from tiny_vit_model import TinyViT


def describe_project():
    return {
        "name": "TinyViT trace fixture",
        "task": "classification",
        "language": "zh-CN",
        "module_paths": ["patch_embed", "blocks.0", "blocks.1", "head"],
        "class_names": ["alpha", "beta", "gamma"],
    }


def describe_stages():
    return [
        {"id": "patches", "label": "Patch embedding", "description": "32×32图像切成16个patch token。", "module_path": "patch_embed", "evidence": "measured"},
        {"id": "layer-1", "label": "Transformer layer 1", "description": "自注意力与MLP更新token。", "module_path": "blocks.0", "evidence": "measured"},
        {"id": "layer-2", "label": "Transformer layer 2", "description": "继续聚合全局信息。", "module_path": "blocks.1", "evidence": "measured"},
        {"id": "classifier", "label": "Classifier", "description": "CLS token映射到三个类别logit。", "module_path": "head", "evidence": "measured"},
    ]


def load_model(context):
    torch.manual_seed(7)
    return TinyViT().to(context.get("device", "cpu"))


def load_sample(sample_ref):
    torch.manual_seed(int(sample_ref))
    return {"image": torch.randn(1, 3, 32, 32), "label": "alpha"}


def run_official(model, sample):
    with torch.inference_mode():
        return model(sample["image"])


def run_traced(model, sample, recorder):
    with torch.inference_mode():
        return model(sample["image"])


def build_visualizations(model, recorder, sample, traced_output):
    layers = []
    for index, block in enumerate(model.blocks, start=1):
        attention = block.last_attention.mean(dim=1)[0, 0, 1:].reshape(4, 4)
        feature = block.last_hidden[0, 0]
        layers.append({
            "index": index,
            "label": "layer {}".format(index),
            "attention": attention.cpu().tolist(),
            "feature": feature.cpu().tolist(),
            "attention_evidence": "measured",
            "feature_evidence": "measured",
        })
    return {"layers": layers, "vectors": [{"label": "CLS feature", "values": layers[-1]["feature"], "evidence": "measured"}]}
