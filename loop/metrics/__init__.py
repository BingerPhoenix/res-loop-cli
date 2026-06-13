"""Metric registry + the ``kind:arg`` spec-string parser.

    function:<module:fn>   a Python callable returning a float (or float, str)
    judge:<rubric.md>      an LLM judge scoring against a markdown rubric
    assert:<test.py>       fraction of pytest cases that pass
"""

from __future__ import annotations

from .assertion import AssertionMetric
from .base import Metric
from .function import FunctionMetric
from .judge import JudgeMetric

__all__ = ["Metric", "FunctionMetric", "JudgeMetric", "AssertionMetric", "build_metric"]


def build_metric(spec: str, *, model: str | None = None) -> Metric:
    """Parse a ``kind:arg`` spec string into a concrete metric adapter."""
    kind, sep, arg = spec.partition(":")
    if not sep or not arg:
        raise ValueError(f"metric spec must be 'kind:arg', got {spec!r}")
    kind = kind.strip().lower()
    if kind == "function":
        return FunctionMetric(arg)
    if kind == "judge":
        return JudgeMetric(arg, model=model)
    if kind == "assert":
        return AssertionMetric(arg)
    raise ValueError(f"unknown metric kind {kind!r} (use function|judge|assert)")
