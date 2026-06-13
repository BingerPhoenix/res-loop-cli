# Silver Stack conventions

The frozen spine for small, open-source, LLM-powered Python CLIs.

- **One model entry point.** Every model call goes through `llm()` (`loop/llm.py`).
  No business-logic module imports the `anthropic` SDK directly. This keeps backends
  swappable (`LLM_BACKEND=anthropic|ollama`) and tests trivially mockable.
- **Tests run fully offline.** The `FakeLLM` fixture scripts replies; outbound network is
  blocked in tests. `pytest` must pass with no API key and no connection.
- **A typed result, not bare strings.** `llm()` returns `LLMResult(text, data, tokens, cost)`.
  Use `.text` for text, `.data` for `json=True`, `.cost_usd` / `.input_tokens` for accounting.
- **Every tool ships** a `SKILL.md` (Anthropic skill format), a `README`, and an MIT license.
- **Lint + format with ruff.** CI runs `ruff check` + `pytest` on every push.
- **Config via env:** `LLM_MODEL`, `LLM_BACKEND`, `ANTHROPIC_API_KEY`, `OLLAMA_HOST`.

## Stack vs. your tool

- **Stack (frozen, reuse as-is):** packaging, the `llm()` shim, the CLI skeleton,
  `pytest` + `FakeLLM` + the no-network guard, ruff/CI, `SKILL`/`README`/`LICENSE`.
- **Your tool (build on top):** your commands, your domain logic, your tests, your examples.
