"""The single entry point for all model calls.

No business-logic module should import the `anthropic` SDK directly. Routing every
call through `llm()` keeps backends swappable (LLM_BACKEND=anthropic|ollama) and makes
tests trivially mockable (see tests/conftest.py FakeLLM).
"""

from __future__ import annotations

import json as _json
import time
import urllib.request
from dataclasses import dataclass
from typing import Any

from . import config

# Rough prices in USD per 1M tokens (input, output). Update as needed; unknown -> 0.
_PRICES: dict[str, tuple[float, float]] = {
    "claude-opus-4-8": (15.0, 75.0),
    "claude-sonnet-4-6": (3.0, 15.0),
    "claude-haiku-4-5": (1.0, 5.0),
}


class LLMError(RuntimeError):
    pass


@dataclass
class LLMResult:
    text: str
    data: Any | None
    model: str
    input_tokens: int
    output_tokens: int
    cost_usd: float

    def __str__(self) -> str:  # so f-strings / str() yield the text
        return self.text


def _cost(model: str, inp: int, out: int) -> float:
    pi, po = _PRICES.get(model, (0.0, 0.0))
    return round(inp / 1e6 * pi + out / 1e6 * po, 6)


def _strip_fences(s: str) -> str:
    s = s.strip()
    if s.startswith("```"):
        s = s.split("\n", 1)[1] if "\n" in s else ""
        if s.endswith("```"):
            s = s.rsplit("```", 1)[0]
    return s.strip()


def _complete_anthropic(prompt, system, max_tokens, temperature, model):
    import anthropic  # lazy: only needed for this backend

    client = anthropic.Anthropic(api_key=config.get_api_key())
    msg = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system or anthropic.NOT_GIVEN,
        messages=[{"role": "user", "content": prompt}],
    )
    text = "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")
    return text, msg.usage.input_tokens, msg.usage.output_tokens


def _complete_ollama(prompt, system, max_tokens, temperature, model):
    messages = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    body = {
        "model": model,
        "stream": False,
        "options": {"temperature": temperature, "num_predict": max_tokens},
        "messages": messages,
    }
    req = urllib.request.Request(
        config.get_ollama_host() + "/api/chat",
        data=_json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req) as r:  # noqa: S310 (trusted local host)
        resp = _json.loads(r.read())
    text = resp.get("message", {}).get("content", "")
    return text, resp.get("prompt_eval_count", 0), resp.get("eval_count", 0)


_BACKENDS = {"anthropic": _complete_anthropic, "ollama": _complete_ollama}


def llm(
    prompt: str,
    *,
    system: str = "",
    max_tokens: int = 1024,
    temperature: float = 0.0,
    json: bool = False,
    model: str | None = None,
    retries: int = 3,
    backoff: float = 1.0,
) -> LLMResult:
    """Make one model call. Returns an LLMResult (.text, .data, token counts, .cost_usd)."""
    model = config.get_model(model)
    backend = _BACKENDS.get(config.get_backend())
    if backend is None:
        raise LLMError(f"unknown LLM_BACKEND={config.get_backend()!r}")

    text = inp = out = None
    for attempt in range(retries):
        try:
            text, inp, out = backend(prompt, system, max_tokens, temperature, model)
            break
        except Exception as e:  # transient errors: retry with exponential backoff
            if attempt == retries - 1:
                raise LLMError(f"llm call failed after {retries} attempts: {e}") from e
            time.sleep(backoff * (2**attempt))

    data = None
    if json:
        try:
            data = _json.loads(_strip_fences(text))
        except Exception:
            # one JSON-repair retry
            repair = (
                "The following was meant to be valid JSON but failed to parse. "
                "Return ONLY corrected, valid JSON, no commentary:\n\n" + text
            )
            text2, inp2, out2 = backend(repair, "", max_tokens, 0.0, model)
            inp += inp2
            out += out2
            data = _json.loads(_strip_fences(text2))  # raises if still invalid
            text = text2

    return LLMResult(
        text=text,
        data=data,
        model=model,
        input_tokens=inp,
        output_tokens=out,
        cost_usd=_cost(model, inp, out),
    )
