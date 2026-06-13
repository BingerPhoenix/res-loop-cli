"""Function metric: pass-rate of the artifact-as-prompt over ``evals.jsonl``.

The artifact is treated as a system prompt. For each eval, we ask the model the
input under that prompt and count a pass when the expected answer appears in the
reply (case-insensitive). Every model call goes through the ``llm()`` shim.

Usage as a metric spec (run from this directory):

    loop run --artifact artifact.md --metric function:score.py:score
"""

from __future__ import annotations

import json
from pathlib import Path

from loop.llm import llm

_EVALS = Path(__file__).with_name("evals.jsonl")


def _load_evals() -> list[dict]:
    rows = []
    for line in _EVALS.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def score(artifact: str) -> tuple[float, str]:
    evals = _load_evals()
    if not evals:
        return 0.0, "no evals"
    passed = 0
    for ev in evals:
        res = llm(ev["input"], system=artifact, temperature=0.0, max_tokens=256)
        if str(ev["expected"]).lower() in res.text.lower():
            passed += 1
    rate = passed / len(evals)
    return rate, f"{passed}/{len(evals)} evals passed"
