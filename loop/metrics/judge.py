"""``judge:<rubric.md>`` — score with an LLM judge against a markdown rubric.

One ``llm(json=True)`` call returns ``{"score": float, "rationale": str}``;
the score is clamped to ``[0, 1]`` and the LLM cost is exposed as
``last_cost_usd`` so the engine can bill it against the run budget.
"""

from __future__ import annotations

from pathlib import Path

from ..llm import llm

_SYSTEM = (
    "You are a strict evaluator. Score the artifact against the rubric and return "
    "ONLY JSON of the form {\"score\": <float 0..1>, \"rationale\": <string>}."
)


class JudgeMetric:
    def __init__(self, rubric_path: str, model: str | None = None) -> None:
        self.rubric = Path(rubric_path).read_text(encoding="utf-8")
        self.model = model
        self.last_cost_usd = 0.0

    def score(self, artifact: str) -> tuple[float, str]:
        prompt = (
            f"# Rubric\n{self.rubric}\n\n"
            f"# Artifact to score\n{artifact}\n\n"
            'Return JSON: {"score": <0..1>, "rationale": "<one sentence>"}'
        )
        res = llm(prompt, system=_SYSTEM, json=True, temperature=0.0, model=self.model)
        self.last_cost_usd = res.cost_usd
        data = res.data or {}
        value = float(data.get("score", 0.0))
        value = max(0.0, min(1.0, value))
        return value, str(data.get("rationale", ""))
