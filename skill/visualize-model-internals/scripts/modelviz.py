#!/usr/bin/env python3
"""CLI for evidence-grounded model-internals visualization bundles."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import importlib.util
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

VERSION = "0.2.0"
EVIDENCE = {"measured", "derived", "schematic", "unavailable"}
CAPABILITIES = (
    "architecture", "architecture_diagram", "experiments", "samples", "stages",
    "layers", "iterations", "decisions", "attention", "vectors", "text",
    "adapter", "alignment", "faithfulness", "provenance",
)
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
TEMPLATE_PATH = SKILL_DIR / "assets" / "site-template" / "index.html"
ADAPTER_TEMPLATE = SCRIPT_DIR / "adapter_template.py"


def utc_now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def safe_relative(root: Path, value: str) -> Optional[Path]:
    candidate = Path(value)
    if candidate.is_absolute() or candidate.drive or ".." in candidate.parts:
        return None
    resolved = (root / candidate).resolve()
    try:
        resolved.relative_to(root.resolve())
    except ValueError:
        return None
    return resolved


def iter_evidence(value: Any) -> Iterable[str]:
    if isinstance(value, dict):
        if "evidence" in value:
            yield str(value["evidence"])
        for nested in value.values():
            for item in iter_evidence(nested):
                yield item
    elif isinstance(value, list):
        for nested in value:
            for item in iter_evidence(nested):
                yield item


def evidence_counts(values: Sequence[Any]) -> Dict[str, int]:
    counts = {key: 0 for key in sorted(EVIDENCE)}
    for value in values:
        for state in iter_evidence(value):
            if state in counts:
                counts[state] += 1
    return counts


def doctor(_args: argparse.Namespace) -> Dict[str, Any]:
    modules: Dict[str, Any] = {}
    for name in ("numpy", "torch", "PIL", "matplotlib"):
        try:
            module = importlib.import_module(name)
            modules[name] = {"available": True, "version": getattr(module, "__version__", None)}
        except Exception as exc:
            modules[name] = {"available": False, "error": str(exc)}
    torch_info = modules.get("torch", {})
    if torch_info.get("available"):
        import torch
        torch_info["cuda_available"] = bool(torch.cuda.is_available())
        torch_info["cuda_device_count"] = int(torch.cuda.device_count()) if torch.cuda.is_available() else 0
        torch_info["devices"] = [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())]
    archify_home = os.environ.get("ARCHIFY_HOME")
    archify_candidates = [
        Path(archify_home) / "bin" / "archify.mjs" if archify_home else None,
        Path.home() / ".agents" / "skills" / "archify" / "bin" / "archify.mjs",
    ]
    archify_cli = next((str(path) for path in archify_candidates if path and path.is_file()), None)
    result = {
        "status": "PASS",
        "modelviz_version": VERSION,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "modules": modules,
        "commands": {name: shutil.which(name) for name in ("node", "npx", "git", "nvidia-smi")},
        "archify": {"available": bool(archify_cli and shutil.which("node")), "cli": archify_cli},
        "core_ready": sys.version_info >= (3, 8),
        "trace_ready": bool(modules.get("numpy", {}).get("available") and modules.get("torch", {}).get("available")),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def _scan_text_files(root: Path) -> Tuple[List[Path], str]:
    selected: List[Path] = []
    chunks: List[str] = []
    ignored = {".git", ".venv", "venv", "node_modules", "__pycache__", "dist", "build"}
    for path in root.rglob("*"):
        if not path.is_file() or any(part in ignored for part in path.parts):
            continue
        if path.suffix.lower() not in {".py", ".ipynb", ".js", ".ts", ".java", ".c", ".cc", ".cpp", ".h", ".hpp", ".m", ".rs", ".go", ".md", ".toml", ".yaml", ".yml", ".json"}:
            continue
        if path.stat().st_size > 1024 * 1024:
            continue
        selected.append(path)
        if len(selected) <= 500:
            try:
                chunks.append(path.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                pass
    return selected, "\n".join(chunks)


def inspect_project(args: argparse.Namespace) -> Dict[str, Any]:
    root = Path(args.repo).resolve()
    if not root.is_dir():
        raise SystemExit("Repository not found: {}".format(root))
    files, corpus = _scan_text_files(root)
    lower = corpus.lower()
    patterns = {
        "source_code": r"\b(def|class|function|fn|func)\b|=>|\bmain\s*\(",
        "pytorch": r"\bimport torch\b|\bfrom torch\b|torch\.nn",
        "numpy": r"\bimport numpy\b|\bfrom numpy\b|\bnp\.",
        "sklearn": r"sklearn|scikit-learn",
        "opencv": r"opencv|\bcv2\b",
        "transformer": r"transformer|multiheadattention|self[_ -]?attention",
        "vit": r"visiontransformer|\bvit[_-]|patch[_ -]?embed",
        "text": r"text[_ -]?(encoder|transformer|features)|tokenizer|prompt",
        # Also match identifiers such as EventAdapter and visual_adapter.
        "adapter": r"adapter",
        "attention": r"attention|attn",
        "training": r"optimizer\.step|\.backward\(|train\(",
        "iteration": r"\bfor\b|\bwhile\b|iteration|epoch|step\(",
        "decision": r"\bif\b|\belse\b|switch|case|threshold|argmax|topk",
        "pipeline": r"pipeline|preprocess|transform|encode|decode|forward|process",
        "graph_algorithm": r"dijkstra|a\*|astar|breadth.first|depth.first|shortest.path|adjacency",
    }
    detections = {key: bool(re.search(pattern, lower)) for key, pattern in patterns.items()}
    checkpoint_files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".pt", ".pth", ".ckpt", ".safetensors", ".onnx", ".pkl", ".joblib"}]
    result_files = [p for p in root.rglob("*") if p.is_file() and (p.name.lower() in {"result.json", "results.json", "metrics.json"} or p.suffix.lower() == ".csv")]
    sample_files = [p for p in root.rglob("*") if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".bmp", ".wav", ".mp3", ".txt", ".csv", ".npy", ".npz", ".json"} and p not in result_files]
    frameworks = [name for name in ("pytorch", "numpy", "sklearn", "opencv") if detections.get(name)]
    has_code = bool(files and detections.get("source_code"))
    capabilities = {
        "architecture": has_code,
        "architecture_diagram": has_code,
        "experiments": bool(result_files),
        "samples": bool(sample_files),
        "stages": has_code and detections["pipeline"],
        "layers": detections["transformer"] or detections["vit"],
        "iterations": detections["iteration"],
        "decisions": detections["decision"],
        "attention": detections["attention"],
        "vectors": bool(checkpoint_files) and bool(frameworks),
        "text": detections["text"],
        "adapter": detections["adapter"],
        "alignment": detections["text"] and bool(frameworks),
        "faithfulness": False,
        "provenance": True,
    }
    if has_code and capabilities["experiments"] and sample_files and (checkpoint_files or not detections["pytorch"]):
        mode = "full-explainer"
    elif has_code and sample_files:
        mode = "assisted-trace"
    elif capabilities["experiments"] and not capabilities["architecture"]:
        mode = "results-only"
    else:
        mode = "architecture-only"
    matrix = []
    needs = {
        "architecture": "source code, paper pseudocode, or an explicit stage list",
        "architecture_diagram": "architecture evidence plus Archify (optional; built-in fallback exists)",
        "experiments": "JSON/CSV result rows",
        "stages": "ordered processing functions/modules and their input/output meaning",
        "vectors": "runnable state/checkpoint + deterministic sample + adapter",
        "attention": "attention-return path or hookable module",
        "alignment": "visual/text encoders and scoring path",
        "faithfulness": "repeatable forward and perturbation protocol",
        "iterations": "loop/iteration state exposed by code or adapter",
        "decisions": "branch, threshold, routing, or selection evidence",
    }
    for key in ("architecture", "architecture_diagram", "stages", "experiments", "vectors", "iterations", "decisions", "attention", "alignment", "faithfulness"):
        matrix.append({"capability": key, "available": bool(capabilities[key]), "needed": None if capabilities[key] else needs[key]})
    if has_code and sample_files and (checkpoint_files or not detections["pytorch"]):
        readiness_level = "C-runnable-trace"
    elif has_code and (sample_files or result_files):
        readiness_level = "B-architecture-plus-evidence"
    elif has_code:
        readiness_level = "A-architecture-only"
    else:
        readiness_level = "0-materials-needed"
    materials = [
        {"name": "论文/README/设计说明", "available": any(p.suffix.lower() == ".md" for p in files), "purpose": "理解目标、术语和预期数据流"},
        {"name": "源代码与入口", "available": has_code, "purpose": "确认真实执行顺序与分支"},
        {"name": "可重复样本", "available": bool(sample_files), "purpose": "展示一条具体输入如何变化"},
        {"name": "权重或运行状态", "available": bool(checkpoint_files) or (has_code and not detections["pytorch"]), "purpose": "执行真实内部追踪"},
        {"name": "实验结果", "available": bool(result_files), "purpose": "比较配置、指标与稳定性"},
        {"name": "可运行环境", "available": False, "purpose": "需在执行前由doctor与冒烟测试确认"},
    ]
    result = {
        "status": "PASS",
        "repository": str(root),
        "mode": mode,
        "readiness_level": readiness_level,
        "frameworks": frameworks or ["unknown"],
        "materials": materials,
        "detections": detections,
        "capabilities": capabilities,
        "capability_matrix": matrix,
        "counts": {
            "scanned_text_files": len(files),
            "checkpoints": len(checkpoint_files),
            "results": len(result_files),
            "sample_candidates": len(sample_files),
        },
        "examples": {
            "checkpoints": [str(p.relative_to(root)) for p in checkpoint_files[:10]],
            "results": [str(p.relative_to(root)) for p in result_files[:10]],
            "samples": [str(p.relative_to(root)) for p in sample_files[:10]],
        },
        "warnings": ["Inspection is heuristic. Confirm model entrypoints and hook paths before execution."],
        "recommended_next_step": "先共同确认最想理解或调试的一个输入→输出问题，再生成适配器和单样本冒烟。",
    }
    if args.output:
        write_json(Path(args.output), result)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def init_adapter(args: argparse.Namespace) -> Dict[str, Any]:
    repo = Path(args.repo).resolve()
    output = Path(args.output).resolve()
    if not repo.is_dir():
        raise SystemExit("Repository not found: {}".format(repo))
    if output.exists() and not args.force:
        raise SystemExit("Output exists; use --force to replace: {}".format(output))
    template = ADAPTER_TEMPLATE.read_text(encoding="utf-8")
    template = template.replace("__REPOSITORY__", str(repo).replace("\\", "\\\\"))
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(template, encoding="utf-8")
    result = {"status": "PASS", "adapter": str(output), "executable": False, "reason": "TODO markers must be resolved and reviewed"}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def _archify_component_type(node: Dict[str, Any]) -> str:
    text = "{} {} {}".format(node.get("label", ""), node.get("description", ""), node.get("group", "")).lower()
    if any(word in text for word in ("input", "source", "sample", "输入", "数据源")):
        return "external"
    if any(word in text for word in ("output", "prediction", "result", "输出", "结果", "预测")):
        return "frontend"
    if any(word in text for word in ("database", "store", "memory", "cache", "数据库", "存储", "状态")):
        return "database"
    if any(word in text for word in ("queue", "stream", "bus", "队列", "消息")):
        return "messagebus"
    return "backend"


def archify_spec_command(args: argparse.Namespace) -> Dict[str, Any]:
    """Create a conservative Archify architecture draft from architecture.json."""
    root = Path(args.bundle).resolve()
    architecture_path = root / "architecture.json"
    if not architecture_path.is_file():
        raise SystemExit("architecture.json is missing")
    architecture = read_json(architecture_path)
    nodes = architecture.get("nodes", [])
    edges = architecture.get("edges", [])
    if not nodes:
        raise SystemExit("architecture.json has no nodes")
    if len(nodes) > 12:
        raise SystemExit("Archify draft supports at most 12 primary nodes; group low-level nodes first")
    ids = {str(node.get("id")) for node in nodes}
    depths = {node_id: 0 for node_id in ids}
    for _ in range(len(nodes)):
        changed = False
        for edge in edges:
            source, target = str(edge.get("source")), str(edge.get("target"))
            if source in depths and target in depths and depths[target] < depths[source] + 1:
                depths[target] = min(len(nodes) - 1, depths[source] + 1)
                changed = True
        if not changed:
            break
    columns: Dict[int, List[str]] = {}
    for node in nodes:
        columns.setdefault(depths[str(node.get("id"))], []).append(str(node.get("id")))
    components = []
    for node in nodes:
        node_id = str(node.get("id"))
        depth = depths[node_id]
        row = columns[depth].index(node_id)
        components.append({
            "id": node_id,
            "type": _archify_component_type(node),
            "label": str(node.get("label", node_id)),
            "sublabel": str(node.get("description", ""))[:72],
            "pos": [40 + depth * 225, 130 + row * 145],
            "size": [170, 72],
        })
    connections = []
    for index, edge in enumerate(edges):
        source, target = str(edge.get("source")), str(edge.get("target"))
        if source not in ids or target not in ids:
            continue
        connections.append({
            "id": "edge-{}".format(index + 1),
            "from": source,
            "to": target,
            "label": str(edge.get("label", "forward")),
            "variant": "emphasis" if index == 0 else "default",
        })
    max_depth = max(depths.values())
    max_rows = max(len(value) for value in columns.values())
    draft = {
        "schema_version": 1,
        "diagram_type": "architecture",
        "meta": {
            "title": str(architecture.get("title", "内部处理结构总览")),
            "locale": "zh-CN" if args.language != "en" else "en",
            "quality_profile": "showcase",
            "viewBox": [max(900, 260 + max_depth * 225), max(520, 260 + max_rows * 145)],
        },
        "components": components,
        "connections": connections,
    }
    output = Path(args.output).resolve()
    write_json(output, draft)
    result = {
        "status": "PASS",
        "output": str(output),
        "components": len(components),
        "connections": len(connections),
        "next": "Review wording/topology, then run Archify validate and deliver. This command does not claim showcase acceptance.",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def _required(value: Dict[str, Any], names: Sequence[str], where: str, errors: List[str]) -> None:
    for name in names:
        if name not in value:
            errors.append("{} missing required field {}".format(where, name))


def validate_bundle_path(root: Path, strict: bool = False) -> Dict[str, Any]:
    errors: List[str] = []
    warnings: List[str] = []
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        return {"status": "FAIL", "errors": ["manifest.json is missing"], "warnings": []}
    try:
        manifest = read_json(manifest_path)
    except Exception as exc:
        return {"status": "FAIL", "errors": ["manifest.json is unreadable: {}".format(exc)], "warnings": []}
    _required(manifest, ("schema_version", "project", "mode", "language", "capabilities", "files", "evidence_coverage"), "manifest", errors)
    if manifest.get("schema_version") != 1:
        errors.append("manifest schema_version must be 1")
    if manifest.get("mode") not in {"architecture-only", "results-only", "bundle-render", "assisted-trace", "full-explainer"}:
        errors.append("invalid mode")
    for state in iter_evidence(manifest):
        if state not in EVIDENCE:
            errors.append("invalid evidence state: {}".format(state))
    file_entries = manifest.get("files", [])
    if strict and not file_entries:
        errors.append("strict validation requires hashed file entries")
    for index, entry in enumerate(file_entries):
        _required(entry, ("path", "bytes", "sha256"), "files[{}]".format(index), errors)
        path = safe_relative(root, str(entry.get("path", "")))
        if path is None:
            errors.append("unsafe manifest path: {}".format(entry.get("path")))
            continue
        if not path.is_file():
            errors.append("missing file: {}".format(entry.get("path")))
            continue
        if path.stat().st_size != int(entry.get("bytes", -1)):
            errors.append("size mismatch: {}".format(entry.get("path")))
        if sha256_file(path) != str(entry.get("sha256", "")):
            errors.append("hash mismatch: {}".format(entry.get("path")))
    capabilities = manifest.get("capabilities", {})
    architecture = None
    experiments = None
    if capabilities.get("architecture"):
        path = root / "architecture.json"
        if not path.is_file():
            errors.append("architecture capability declared but architecture.json is missing")
        else:
            architecture = read_json(path)
            _required(architecture, ("schema_version", "nodes", "edges"), "architecture", errors)
    if capabilities.get("architecture_diagram"):
        diagram = manifest.get("architecture_diagram", {})
        _required(diagram, ("path", "format", "evidence"), "architecture_diagram", errors)
        diagram_path = safe_relative(root, str(diagram.get("path", "")))
        if diagram_path is None or not diagram_path.is_file():
            errors.append("architecture_diagram capability declared but its file is missing or unsafe")
        if diagram.get("format") not in {"archify-html", "html"}:
            errors.append("unsupported architecture_diagram format")
    if capabilities.get("experiments"):
        path = root / "experiments.json"
        if not path.is_file():
            errors.append("experiments capability declared but experiments.json is missing")
        else:
            experiments = read_json(path)
            _required(experiments, ("schema_version", "rows"), "experiments", errors)
            for idx, row in enumerate(experiments.get("rows", [])):
                _required(row, ("dataset", "method", "x_name", "x_value", "seed", "metric", "value", "evidence"), "experiments.rows[{}]".format(idx), errors)
                if row.get("evidence") not in EVIDENCE:
                    errors.append("invalid experiment evidence at row {}".format(idx))
                for field in ("x_value", "value", "reference_value"):
                    value = row.get(field)
                    if value is not None and (not isinstance(value, (int, float)) or not math.isfinite(float(value))):
                        errors.append("non-finite experiment {} at row {}".format(field, idx))
    traces: List[Any] = []
    trace_paths = sorted((root / "samples").glob("*/trace.json")) if (root / "samples").is_dir() else []
    if capabilities.get("samples") and not trace_paths:
        errors.append("samples capability declared but no samples/*/trace.json exists")
    for path in trace_paths:
        trace = read_json(path)
        traces.append(trace)
        _required(trace, ("schema_version", "sample", "prediction", "stages", "tensors", "visualizations"), str(path.relative_to(root)), errors)
        for state in iter_evidence(trace):
            if state not in EVIDENCE:
                errors.append("invalid evidence state in {}: {}".format(path.relative_to(root), state))
        equivalence = trace.get("forward_equivalence") or {}
        diff = equivalence.get("max_abs_diff")
        threshold = equivalence.get("threshold", 1e-4)
        if diff is not None and float(diff) > float(threshold):
            errors.append("forward equivalence failed in {}: {} > {}".format(path.relative_to(root), diff, threshold))
        for tensor in trace.get("tensors", []):
            shape = tensor.get("shape", [])
            if any(int(dim) <= 0 for dim in shape):
                errors.append("zero/negative tensor dimension in {}: {}".format(path.relative_to(root), tensor.get("name")))
            if tensor.get("finite") is False:
                errors.append("non-finite tensor in {}: {}".format(path.relative_to(root), tensor.get("name")))
            for value in tensor.get("stats", {}).values():
                if isinstance(value, (int, float)) and not math.isfinite(float(value)):
                    errors.append("non-finite tensor stat in {}: {}".format(path.relative_to(root), tensor.get("name")))
    actual_coverage = evidence_counts([manifest.get("limitations", []), manifest.get("architecture_diagram", {}), architecture or {}, experiments or {}, traces])
    declared = manifest.get("evidence_coverage", {})
    if declared and any(int(declared.get(key, 0)) != actual_coverage[key] for key in actual_coverage):
        warnings.append("declared evidence_coverage differs from recomputed coverage")
    status = "PASS" if not errors else "FAIL"
    return {
        "status": status,
        "bundle": str(root),
        "errors": errors,
        "warnings": warnings,
        "counts": {"files": len(file_entries), "traces": len(traces), "experiment_rows": len((experiments or {}).get("rows", []))},
        "evidence_coverage": actual_coverage,
    }


def validate_command(args: argparse.Namespace) -> Dict[str, Any]:
    result = validate_bundle_path(Path(args.bundle).resolve(), strict=args.strict)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if result["status"] != "PASS":
        raise SystemExit(1)
    return result


def _load_bundle_payload(root: Path) -> Dict[str, Any]:
    manifest = read_json(root / "manifest.json")
    payload: Dict[str, Any] = {"manifest": manifest, "architecture": None, "architecture_diagram": None, "experiments": None, "traces": []}
    if (root / "architecture.json").is_file():
        payload["architecture"] = read_json(root / "architecture.json")
    if (root / "experiments.json").is_file():
        payload["experiments"] = read_json(root / "experiments.json")
    diagram = manifest.get("architecture_diagram")
    if isinstance(diagram, dict):
        diagram_path = safe_relative(root, str(diagram.get("path", "")))
        if diagram_path and diagram_path.is_file():
            payload["architecture_diagram"] = dict(diagram)
            payload["architecture_diagram"]["html"] = diagram_path.read_text(encoding="utf-8")
    for path in sorted((root / "samples").glob("*/trace.json")) if (root / "samples").is_dir() else []:
        trace = read_json(path)
        trace["_relative_path"] = path.relative_to(root).as_posix()
        payload["traces"].append(trace)
    payload["generated_at"] = utc_now()
    payload["modelviz_version"] = VERSION
    return payload


def render_command(args: argparse.Namespace) -> Dict[str, Any]:
    root = Path(args.bundle).resolve()
    validation = validate_bundle_path(root, strict=args.strict)
    if validation["status"] != "PASS":
        print(json.dumps(validation, indent=2, ensure_ascii=False))
        raise SystemExit(1)
    payload = _load_bundle_payload(root)
    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    title = payload["manifest"].get("project", {}).get("name", "Model internals")
    encoded = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    document = template.replace("__MODEL_VIZ_TITLE__", html.escape(str(title))).replace("__MODEL_VIZ_DATA__", encoded)
    output = Path(args.output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(document, encoding="utf-8")
    result = {
        "status": "PASS",
        "site": str(output),
        "bytes": output.stat().st_size,
        "sha256": sha256_file(output),
        "validation": validation,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def verify_command(args: argparse.Namespace) -> Dict[str, Any]:
    path = Path(args.site).resolve()
    errors: List[str] = []
    warnings: List[str] = []
    if not path.is_file():
        raise SystemExit("Site not found: {}".format(path))
    text = path.read_text(encoding="utf-8")
    required = (
        "id=\"themeMode\"", "id=\"architectureSection\"", "id=\"archifyFrame\"",
        "id=\"readinessSection\"", "id=\"provenanceSection\"", "MODEL_VIZ_DATA",
    )
    for marker in required:
        if marker not in text:
            errors.append("missing site marker: {}".format(marker))
    external = re.findall(r"(?:src|href)=[\"'](https?://[^\"']+)", text, flags=re.I)
    if external:
        errors.append("external resources present: {}".format(external[:5]))
    for forbidden in ("fetch(", "XMLHttpRequest", "WebSocket("):
        if forbidden in text:
            errors.append("forbidden network API present: {}".format(forbidden))
    if "file://" in text:
        warnings.append("literal file:// reference present")
    result = {
        "status": "PASS" if not errors else "FAIL",
        "site": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "errors": errors,
        "warnings": warnings,
        "browser_visual_review": "pending",
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    if errors:
        raise SystemExit(1)
    return result


def normalize_results(args: argparse.Namespace) -> Dict[str, Any]:
    source = Path(args.input).resolve()
    rows: List[Dict[str, Any]] = []
    if source.suffix.lower() == ".csv":
        with source.open("r", encoding="utf-8-sig", newline="") as handle:
            raw_rows = list(csv.DictReader(handle))
    else:
        payload = read_json(source)
        raw_rows = payload.get("rows", payload) if isinstance(payload, dict) else payload
    aliases = {
        "dataset": ("dataset", "data"), "method": ("method", "adapter", "variant"),
        "x_name": ("x_name", "axis", "variable"), "x_value": ("x_value", "shot", "shots", "epoch"),
        "seed": ("seed", "run"), "metric": ("metric", "metric_name"), "value": ("value", "accuracy", "score"),
        "reference_value": ("reference_value", "paper", "paper_value", "target"),
    }
    def pick(row: Dict[str, Any], key: str, default: Any = None) -> Any:
        for candidate in aliases[key]:
            if candidate in row and row[candidate] not in (None, ""):
                return row[candidate]
        return default
    for raw in raw_rows:
        x_name = pick(raw, "x_name", "shot" if any(k in raw for k in ("shot", "shots")) else "x")
        reference = pick(raw, "reference_value")
        rows.append({
            "dataset": str(pick(raw, "dataset", "default")),
            "method": str(pick(raw, "method", "model")),
            "x_name": str(x_name),
            "x_value": float(pick(raw, "x_value", 0)),
            "seed": int(pick(raw, "seed", 0)) if str(pick(raw, "seed", 0)).isdigit() else str(pick(raw, "seed", 0)),
            "metric": str(pick(raw, "metric", "score")),
            "value": float(pick(raw, "value")),
            "reference_value": None if reference in (None, "") else float(reference),
            "evidence": "measured",
            "status": str(raw.get("status", "PASS")),
        })
    output = {"schema_version": 1, "rows": rows}
    write_json(Path(args.output), output)
    result = {"status": "PASS", "output": str(Path(args.output).resolve()), "rows": len(rows)}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def _load_module(path: Path) -> Any:
    spec = importlib.util.spec_from_file_location("modelviz_project_adapter", str(path))
    if spec is None or spec.loader is None:
        raise RuntimeError("Cannot load adapter: {}".format(path))
    module = importlib.util.module_from_spec(spec)
    adapter_dir = str(path.parent)
    inserted = adapter_dir not in sys.path
    if inserted:
        sys.path.insert(0, adapter_dir)
    try:
        spec.loader.exec_module(module)
    finally:
        if inserted and sys.path and sys.path[0] == adapter_dir:
            sys.path.pop(0)
    return module


def _to_vector(value: Any) -> List[float]:
    if isinstance(value, (int, float)):
        return [float(value)]
    try:
        import torch
        if torch.is_tensor(value):
            return value.detach().to("cpu").float().reshape(-1).tolist()
    except ImportError:
        pass
    try:
        import numpy as np
        if isinstance(value, np.ndarray):
            return np.asarray(value, dtype=float).reshape(-1).tolist()
    except ImportError:
        pass
    if isinstance(value, dict):
        for key in ("logits", "scores", "output"):
            if key in value:
                return _to_vector(value[key])
    if isinstance(value, (list, tuple)):
        if value and isinstance(value[0], (int, float)):
            return [float(x) for x in value]
        if value:
            return _to_vector(value[0])
    raise TypeError("Could not extract logits from adapter output")


def _seal_bundle(root: Path, manifest: Dict[str, Any]) -> None:
    entries = []
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.name != "manifest.json"):
        entries.append({"path": path.relative_to(root).as_posix(), "bytes": path.stat().st_size, "sha256": sha256_file(path)})
    manifest["files"] = entries
    write_json(root / "manifest.json", manifest)


def seal_command(args: argparse.Namespace) -> Dict[str, Any]:
    root = Path(args.bundle).resolve()
    manifest_path = root / "manifest.json"
    if not manifest_path.is_file():
        raise SystemExit("manifest.json is missing")
    manifest = read_json(manifest_path)
    values: List[Any] = [manifest.get("limitations", []), manifest.get("architecture_diagram", {})]
    for candidate in (root / "architecture.json", root / "experiments.json"):
        if candidate.is_file():
            values.append(read_json(candidate))
    if (root / "samples").is_dir():
        values.extend(read_json(path) for path in sorted((root / "samples").glob("*/trace.json")))
    manifest["evidence_coverage"] = evidence_counts(values)
    manifest["sealed_at"] = utc_now()
    manifest["modelviz_version"] = VERSION
    _seal_bundle(root, manifest)
    result = {"status": "PASS", "bundle": str(root), "files": len(manifest["files"]), "evidence_coverage": manifest["evidence_coverage"]}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def trace_command(args: argparse.Namespace) -> Dict[str, Any]:
    if not args.allow_execute:
        raise SystemExit("Refusing model execution without --allow-execute")
    adapter_path = Path(args.adapter).resolve()
    source = adapter_path.read_text(encoding="utf-8")
    if "TODO" in source or "NotImplementedError" in source:
        raise SystemExit("Adapter still contains TODO/NotImplementedError markers")
    module = _load_module(adapter_path)
    for name in ("describe_project", "describe_stages", "load_model", "load_sample", "run_official", "run_traced"):
        if not callable(getattr(module, name, None)):
            raise SystemExit("Adapter missing callable: {}".format(name))
    from hook_recorder import HookRecorder
    description = module.describe_project()
    stages = module.describe_stages()
    model = module.load_model({"device": args.device, "checkpoint": args.checkpoint})
    if hasattr(model, "eval"):
        model.eval()
    sample = module.load_sample(args.sample_ref)
    official = module.run_official(model, sample)
    recorder = HookRecorder(model, description.get("module_paths", []), capture_inputs=args.capture_inputs)
    with recorder:
        traced = module.run_traced(model, sample, recorder)
    official_values = _to_vector(official)
    traced_values = _to_vector(traced)
    if len(official_values) != len(traced_values):
        raise SystemExit("Official/traced output lengths differ")
    diff = max((abs(a - b) for a, b in zip(official_values, traced_values)), default=0.0)
    if diff > args.threshold:
        raise SystemExit("Forward equivalence failed: {} > {}".format(diff, args.threshold))
    root = Path(args.output).resolve()
    sample_id = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(args.sample_ref)).strip("-") or "sample"
    tensor_rel = "tensors/{}.npz".format(sample_id)
    recorder.save_npz(root / tensor_rel)
    predicted = max(range(len(traced_values)), key=lambda i: traced_values[i]) if traced_values else None
    top = sorted(range(len(traced_values)), key=lambda i: traced_values[i], reverse=True)[:5]
    class_names = description.get("class_names", [])
    if traced_values:
        maximum = max(traced_values)
        exp_values = [math.exp(value - maximum) for value in traced_values]
        denominator = sum(exp_values) or 1.0
        probabilities = [value / denominator for value in exp_values]
    else:
        probabilities = []
    build_visualizations = getattr(module, "build_visualizations", None)
    visualizations = build_visualizations(model, recorder, sample, traced) if callable(build_visualizations) else {}
    sample_label = sample.get("label", "unknown") if isinstance(sample, dict) else getattr(sample, "label", "unknown")
    trace = {
        "schema_version": 1,
        "sample": {"id": sample_id, "label": str(sample_label), "source_ref": str(args.sample_ref), "evidence": "measured"},
        "prediction": {
            "predicted": class_names[predicted] if predicted is not None and predicted < len(class_names) else predicted,
            "top_k": [{
                "index": i,
                "label": class_names[i] if i < len(class_names) else str(i),
                "logit": traced_values[i],
                "probability": probabilities[i],
            } for i in top],
            "evidence": "measured",
        },
        "stages": stages,
        "tensors": recorder.tensor_records(tensor_rel),
        "visualizations": visualizations,
        "forward_equivalence": {"max_abs_diff": diff, "threshold": args.threshold, "status": "PASS", "evidence": "derived"},
        "faithfulness": None,
    }
    trace_path = root / "samples" / sample_id / "trace.json"
    write_json(trace_path, trace)
    describe_connections = getattr(module, "describe_connections", None)
    described_edges = describe_connections() if callable(describe_connections) else description.get("connections")
    architecture = {
        "schema_version": 1,
        "title": description.get("name", "Model architecture"),
        "nodes": [{"id": s["id"], "label": s["label"], "description": s.get("description", ""), "group": s.get("group", "model"), "module_path": s.get("module_path"), "evidence": s.get("evidence", "measured")} for s in stages],
        "edges": described_edges or [{"source": stages[i]["id"], "target": stages[i + 1]["id"], "label": "forward", "evidence": "measured"} for i in range(max(0, len(stages) - 1))],
    }
    write_json(root / "architecture.json", architecture)
    caps = {key: False for key in CAPABILITIES}
    caps.update({"architecture": True, "samples": True, "stages": bool(stages), "vectors": bool(trace["tensors"]), "provenance": True})
    caps["layers"] = any("layer" in s.get("id", "").lower() or "transformer" in s.get("label", "").lower() for s in stages)
    caps["text"] = bool(description.get("text_encoder"))
    caps["adapter"] = any("adapter" in s.get("label", "").lower() for s in stages)
    caps["alignment"] = caps["text"] and bool(traced_values)
    manifest = {
        "schema_version": 1,
        "project": {"name": description.get("name", "Model or algorithm"), "kind": description.get("kind", "model"), "task": description.get("task", "inference"), "framework": description.get("framework", "python"), "summary": description.get("summary", "")},
        "mode": "assisted-trace",
        "language": description.get("language", "auto"),
        "capabilities": caps,
        "materials": description.get("materials", []),
        "files": [],
        "evidence_coverage": evidence_counts([architecture, trace]),
        "limitations": [{"text": "Faithfulness perturbation was not run.", "evidence": "unavailable"}],
        "generated_at": utc_now(),
        "modelviz_version": VERSION,
    }
    _seal_bundle(root, manifest)
    result = {"status": "PASS", "bundle": str(root), "sample": sample_id, "max_abs_diff": diff, "hooks": len(recorder.arrays), "hook_warnings": recorder.errors}
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def build_command(args: argparse.Namespace) -> Dict[str, Any]:
    """Validate, render, and statically verify a bundle in one command."""
    validation = validate_bundle_path(Path(args.bundle).resolve(), strict=args.strict)
    if validation["status"] != "PASS":
        raise SystemExit(json.dumps(validation, indent=2, ensure_ascii=False))
    rendered = render_command(argparse.Namespace(bundle=args.bundle, output=args.output, strict=args.strict))
    verified = verify_command(argparse.Namespace(site=args.output))
    result = {
        "status": "PASS",
        "site": rendered["site"],
        "sha256": rendered["sha256"],
        "offline_verification": {
            "errors": verified["errors"],
            "warnings": verified["warnings"],
            "bytes": verified["bytes"],
        },
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="modelviz", description=__doc__)
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("doctor"); p.set_defaults(func=doctor)
    p = sub.add_parser("inspect"); p.add_argument("--repo", required=True); p.add_argument("--output"); p.set_defaults(func=inspect_project)
    p = sub.add_parser("init-adapter"); p.add_argument("--repo", required=True); p.add_argument("--output", required=True); p.add_argument("--force", action="store_true"); p.set_defaults(func=init_adapter)
    p = sub.add_parser("archify-spec"); p.add_argument("--bundle", required=True); p.add_argument("--output", required=True); p.add_argument("--language", choices=("zh-CN", "en"), default="zh-CN"); p.set_defaults(func=archify_spec_command)
    p = sub.add_parser("normalize-results"); p.add_argument("--input", required=True); p.add_argument("--output", required=True); p.set_defaults(func=normalize_results)
    p = sub.add_parser("seal"); p.add_argument("--bundle", required=True); p.set_defaults(func=seal_command)
    p = sub.add_parser("validate"); p.add_argument("--bundle", required=True); p.add_argument("--strict", action="store_true"); p.set_defaults(func=validate_command)
    p = sub.add_parser("render"); p.add_argument("--bundle", required=True); p.add_argument("--output", required=True); p.add_argument("--strict", action="store_true"); p.set_defaults(func=render_command)
    p = sub.add_parser("build"); p.add_argument("--bundle", required=True); p.add_argument("--output", required=True); p.add_argument("--strict", action="store_true"); p.set_defaults(func=build_command)
    p = sub.add_parser("verify"); p.add_argument("--site", required=True); p.set_defaults(func=verify_command)
    p = sub.add_parser("trace"); p.add_argument("--adapter", required=True); p.add_argument("--sample-ref", required=True); p.add_argument("--output", required=True); p.add_argument("--device", default="cpu"); p.add_argument("--checkpoint"); p.add_argument("--threshold", type=float, default=1e-4); p.add_argument("--capture-inputs", action="store_true"); p.add_argument("--allow-execute", action="store_true"); p.set_defaults(func=trace_command)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    args.func(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
