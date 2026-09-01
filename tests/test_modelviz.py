import argparse
import csv
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT_DIR = ROOT / "skill" / "visualize-model-internals" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
SPEC = importlib.util.spec_from_file_location("modelviz", SCRIPT_DIR / "modelviz.py")
modelviz = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(modelviz)


class ModelvizTests(unittest.TestCase):
    def test_examples_strictly_validate(self):
        for name in ("minimal-bundle", "eventclip-lite", "vit-classifier", "iterative-algorithm"):
            result = modelviz.validate_bundle_path(ROOT / "examples" / name, strict=True)
            self.assertEqual(result["status"], "PASS", result)

    def test_renderer_is_offline_and_capability_driven(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "index.html"
            args = argparse.Namespace(bundle=str(ROOT / "examples" / "vit-classifier"), output=str(output), strict=True)
            modelviz.render_command(args)
            text = output.read_text(encoding="utf-8")
            self.assertIn("MODEL_VIZ_DATA", text)
            self.assertNotIn("https://", text)
            self.assertIn('"alignment":false', text)
            self.assertIn('id="themeMode"', text)

    def test_eventclip_renderer_embeds_archify_at_the_top(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "index.html"
            args = argparse.Namespace(bundle=str(ROOT / "examples" / "eventclip-lite"), output=str(output), strict=True)
            modelviz.render_command(args)
            text = output.read_text(encoding="utf-8")
            self.assertIn('id="archifyFrame"', text)
            self.assertIn('"format":"archify-html"', text)
            self.assertIn("EventCLIP 内部数据流总览", text)

    def test_unsafe_manifest_path_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            manifest = {
                "schema_version": 1,
                "project": {"name": "x", "task": "classification", "framework": "pytorch"},
                "mode": "results-only", "language": "en",
                "capabilities": {},
                "files": [{"path": "../escape.txt", "bytes": 0, "sha256": "0" * 64}],
                "evidence_coverage": {"measured": 0, "derived": 0, "schematic": 0, "unavailable": 0},
            }
            modelviz.write_json(root / "manifest.json", manifest)
            result = modelviz.validate_bundle_path(root, strict=True)
            self.assertEqual(result["status"], "FAIL")
            self.assertTrue(any("unsafe" in error for error in result["errors"]))

    def test_normalize_csv(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source = root / "results.csv"
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=["dataset", "adapter", "shot", "seed", "accuracy", "paper"])
                writer.writeheader()
                writer.writerow({"dataset": "D", "adapter": "joint", "shot": 5, "seed": 0, "accuracy": 82.5, "paper": 83.0})
            output = root / "experiments.json"
            modelviz.normalize_results(argparse.Namespace(input=str(source), output=str(output)))
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["rows"][0]["method"], "joint")
            self.assertEqual(payload["rows"][0]["reference_value"], 83.0)

    def test_inspect_detects_pytorch_and_adapter_without_execution(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            (repo / "model.py").write_text("import torch\nclass EventAdapter(torch.nn.Module):\n    pass\n# transformer attention text_encoder\n", encoding="utf-8")
            (repo / "result.json").write_text("{}", encoding="utf-8")
            output = repo / "inspection.json"
            result = modelviz.inspect_project(argparse.Namespace(repo=str(repo), output=str(output)))
            self.assertTrue(result["detections"]["pytorch"])
            self.assertTrue(result["capabilities"]["adapter"])
            self.assertTrue(output.is_file())

    def test_inspect_detects_generic_iterative_algorithm(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp)
            (repo / "solver.py").write_text(
                "import numpy as np\n"
                "def shortest_path(graph):\n"
                "    for node in graph:\n"
                "        if graph[node]:\n"
                "            pass\n",
                encoding="utf-8",
            )
            result = modelviz.inspect_project(argparse.Namespace(repo=str(repo), output=None))
            self.assertIn("numpy", result["frameworks"])
            self.assertTrue(result["capabilities"]["architecture"])
            self.assertTrue(result["capabilities"]["iterations"])
            self.assertTrue(result["capabilities"]["decisions"])

    def test_archify_spec_is_generated_from_architecture(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "diagram.archify.json"
            result = modelviz.archify_spec_command(argparse.Namespace(
                bundle=str(ROOT / "examples" / "minimal-bundle"),
                output=str(output),
                language="en",
            ))
            self.assertEqual(result["status"], "PASS")
            payload = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(payload["diagram_type"], "architecture")
            self.assertGreater(len(payload["components"]), 0)

    def test_generated_adapter_is_inert(self):
        with tempfile.TemporaryDirectory() as temp:
            repo = Path(temp) / "repo"
            repo.mkdir()
            output = Path(temp) / "adapter.py"
            result = modelviz.init_adapter(argparse.Namespace(repo=str(repo), output=str(output), force=False))
            self.assertFalse(result["executable"])
            source = output.read_text(encoding="utf-8")
            self.assertIn("NotImplementedError", source)
            self.assertIn(str(repo).replace("\\", "\\\\"), source)

    def test_trace_requires_explicit_authorization(self):
        args = argparse.Namespace(allow_execute=False)
        with self.assertRaises(SystemExit):
            modelviz.trace_command(args)


class HookRecorderTests(unittest.TestCase):
    def test_generic_recorder_records_explicit_algorithm_state(self):
        from hook_recorder import HookRecorder
        recorder = HookRecorder(object(), [])
        with recorder:
            recorder.record("iteration.distances", [0.0, 2.0, 5.0])
        self.assertEqual(recorder.handles, [])
        self.assertIn("iteration.distances", recorder.arrays)
        self.assertTrue(recorder.tensor_records()[0]["finite"])

    def test_hook_recorder_removes_hooks(self):
        try:
            import torch
        except ImportError:
            self.skipTest("PyTorch is not installed")
        from hook_recorder import HookRecorder
        model = torch.nn.Sequential(torch.nn.Linear(4, 3), torch.nn.ReLU())
        recorder = HookRecorder(model, ["0", "1"])
        with recorder:
            model(torch.ones(1, 4))
        self.assertEqual(recorder.handles, [])
        self.assertIn("0.output", recorder.arrays)
        self.assertTrue(all(record["finite"] for record in recorder.tensor_records()))

    def test_tiny_vit_real_trace_and_forward_gate(self):
        try:
            import torch  # noqa: F401
        except ImportError:
            self.skipTest("PyTorch is not installed")
        fixture = ROOT / "tests" / "fixtures" / "tiny_vit" / "adapter.py"
        with tempfile.TemporaryDirectory() as temp:
            result = modelviz.trace_command(argparse.Namespace(
                adapter=str(fixture), sample_ref="7", output=temp, device="cpu",
                checkpoint=None, threshold=1e-4, capture_inputs=False, allow_execute=True,
            ))
            self.assertEqual(result["status"], "PASS")
            trace = json.loads((Path(temp) / "samples" / "7" / "trace.json").read_text(encoding="utf-8"))
            self.assertEqual(trace["forward_equivalence"]["status"], "PASS")
            self.assertEqual(len(trace["visualizations"]["layers"]), 2)
            self.assertTrue(all(item["finite"] for item in trace["tensors"]))


if __name__ == "__main__":
    unittest.main()
