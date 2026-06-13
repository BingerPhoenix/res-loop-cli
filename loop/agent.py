"""The proposer: one ``llm()`` call that rewrites the artifact to score higher.

A full-artifact rewrite (not a diff) keeps parsing trivial — the model's reply
*is* the candidate. Temperature is low but nonzero so candidates vary between
rounds; ``--seed`` is recorded for reproducibility (the shim has no seed param).
"""

from __future__ import annotations

from dataclasses import dataclass

from .llm import llm

_SYSTEM = (
    "You are improving a text artifact to maximize a metric. "
    "Return ONLY the revised artifact — no commentary, no explanation, no code fences."
)


@dataclass
class Proposal:
    text: str
    cost_usd: float
    input_tokens: int
    output_tokens: int


def propose(
    *,
    current: str,
    last_score: float,
    last_rationale: str = "",
    task_hint: str = "",
    model: str | None = None,
    seed: int | None = None,  # noqa: ARG001 (recorded for reproducibility, not sent)
    temperature: float = 0.4,
    max_tokens: int = 2048,
) -> Proposal:
    """Make one model call and return a revised-artifact candidate."""
    hint = f"\n\nTask hint: {task_hint}" if task_hint else ""
    note = f"\n\nThe previous attempt scored {last_score:.4f}." + (
        f" Reviewer note: {last_rationale}" if last_rationale else ""
    )
    prompt = (
        "Here is the current artifact. Rewrite it so it scores higher on the metric. "
        "Keep what works; change what doesn't. Return the full revised artifact only."
        f"{hint}{note}\n\n--- CURRENT ARTIFACT ---\n{current}"
    )
    res = llm(prompt, system=_SYSTEM, temperature=temperature, max_tokens=max_tokens, model=model)
    return Proposal(
        text=res.text.strip(),
        cost_usd=res.cost_usd,
        input_tokens=res.input_tokens,
        output_tokens=res.output_tokens,
    )
