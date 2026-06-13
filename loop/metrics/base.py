"""The Metric protocol every adapter satisfies."""

from __future__ import annotations

from typing import Protocol, runtime_checkable


@runtime_checkable
class Metric(Protocol):
    """Score a text artifact. Higher is better.

    ``score`` returns ``(value, rationale)`` where *value* is a float (commonly
    in ``[0, 1]`` but any float works) and *rationale* is a short human note.
    Adapters may also expose ``last_cost_usd`` so the engine can bill metric
    calls (e.g. an LLM judge) against the run budget.
    """

    def score(self, artifact: str) -> tuple[float, str]: ...
