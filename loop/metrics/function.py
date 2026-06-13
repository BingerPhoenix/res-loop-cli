"""``function:<module:fn>`` — score with a plain Python callable.

The callable takes the artifact string and returns either a float, or a
``(float, rationale)`` tuple. The module part may be a dotted import path
(``mypkg.mod:score``) or a path to a ``.py`` file (``./score.py:score``).
"""

from __future__ import annotations

import importlib
import importlib.util
import os
from collections.abc import Callable
from pathlib import Path


def _load_fn(spec: str) -> Callable[[str], object]:
    module_part, fn_name = spec.rsplit(":", 1)
    if module_part.endswith(".py") or "/" in module_part or os.sep in module_part:
        path = Path(module_part)
        loaded = importlib.util.spec_from_file_location(path.stem, path)
        if loaded is None or loaded.loader is None:
            raise ImportError(f"cannot load module from {path!r}")
        mod = importlib.util.module_from_spec(loaded)
        loaded.loader.exec_module(mod)
    else:
        mod = importlib.import_module(module_part)
    return getattr(mod, fn_name)


class FunctionMetric:
    def __init__(self, spec: str) -> None:
        self.fn = _load_fn(spec)
        self.last_cost_usd = 0.0

    def score(self, artifact: str) -> tuple[float, str]:
        out = self.fn(artifact)
        if isinstance(out, tuple):
            value, rationale = out[0], out[1]
            return float(value), str(rationale)
        return float(out), ""
