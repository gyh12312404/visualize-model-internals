#!/usr/bin/env python3
"""Recorder for explicit algorithm stages and optional PyTorch forward hooks."""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional


def _first_tensor(value: Any) -> Any:
    try:
        import torch
        if torch.is_tensor(value):
            return value
    except ImportError:
        pass
    try:
        import numpy as np
        if isinstance(value, np.ndarray) or np.isscalar(value):
            return value
    except ImportError:
        pass
    if isinstance(value, dict):
        for key in ("logits", "last_hidden_state", "hidden_states", "output"):
            if key in value:
                found = _first_tensor(value[key])
                if found is not None:
                    return found
        for item in value.values():
            found = _first_tensor(item)
            if found is not None:
                return found
    if isinstance(value, (list, tuple)):
        try:
            import numpy as np
            array = np.asarray(value)
            if array.dtype != object:
                return array
        except Exception:
            pass
        for item in value:
            found = _first_tensor(item)
            if found is not None:
                return found
    return None


class HookRecorder:
    """Capture explicit stage values and detached arrays from hookable modules."""

    def __init__(self, model: Any, module_paths: Iterable[str], capture_inputs: bool = False):
        self.model = model
        self.module_paths = list(module_paths)
        self.capture_inputs = bool(capture_inputs)
        self.arrays: Dict[str, Any] = {}
        self.handles: List[Any] = []
        self.errors: List[str] = []

    def _capture(self, name: str, value: Any) -> None:
        tensor = _first_tensor(value)
        if tensor is None:
            self.errors.append("{}: no tensor-like value".format(name))
            return
        if hasattr(tensor, "detach") and hasattr(tensor, "to"):
            array = tensor.detach().to("cpu").contiguous().numpy()
        else:
            import numpy as np
            array = np.asarray(tensor)
        self.arrays[name] = array

    def record(self, name: str, value: Any) -> None:
        """Record an explicit intermediate value from any Python algorithm."""
        self._capture(name, value)

    def _hook(self, name: str):
        def callback(_module: Any, inputs: Any, output: Any) -> None:
            if self.capture_inputs:
                self._capture(name + ".input", inputs)
            self._capture(name + ".output", output)
        return callback

    def __enter__(self) -> "HookRecorder":
        if not self.module_paths:
            return self
        if not hasattr(self.model, "named_modules"):
            raise TypeError("module_paths require a model with named_modules(); use recorder.record() for generic algorithms")
        modules = dict(self.model.named_modules())
        missing = [name for name in self.module_paths if name not in modules]
        if missing:
            raise KeyError("Unknown module paths: {}".format(", ".join(missing)))
        for name in self.module_paths:
            self.handles.append(modules[name].register_forward_hook(self._hook(name)))
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> None:
        for handle in self.handles:
            handle.remove()
        self.handles = []

    def tensor_records(self, npz_path: Optional[str] = None) -> List[Dict[str, Any]]:
        import numpy as np
        records: List[Dict[str, Any]] = []
        for name, array in sorted(self.arrays.items()):
            data = np.asarray(array)
            finite = bool(np.isfinite(data).all()) if np.issubdtype(data.dtype, np.number) else True
            record: Dict[str, Any] = {
                "name": name,
                "stage": name.rsplit(".", 1)[0],
                "shape": list(data.shape),
                "dtype": str(data.dtype),
                "evidence": "measured",
                "finite": finite,
                "stats": {},
            }
            if data.size and np.issubdtype(data.dtype, np.number):
                record["stats"] = {
                    "min": float(np.nanmin(data)),
                    "max": float(np.nanmax(data)),
                    "mean": float(np.nanmean(data)),
                    "std": float(np.nanstd(data)),
                }
            if npz_path:
                record["path"] = npz_path
                record["npz_key"] = name
            records.append(record)
        return records

    def save_npz(self, path: Path) -> str:
        import numpy as np
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(str(path), **self.arrays)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return digest
