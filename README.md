# Silver Stack — Python CLI template

A frozen skeleton for small, open-source, LLM-powered command-line tools. Clone once,
rename, and build your tool on top. The web equivalent is the Golden Stack (Next.js +
Supabase + Stripe); this is its CLI sibling.

## Quickstart

```bash
python scripts/rename.py <your_tool_name>   # rename the package + entry point
make install                                 # pip install -e ".[dev]"
make test                                    # pytest, fully offline
<your_tool_name> hello --name you
```

## What you get (the spine — don't rewrite it)

- `loop/llm.py` — the one model-call shim. Backends (anthropic + ollama), retry/backoff,
  JSON-repair retry, token + cost accounting. Returns an `LLMResult` (`.text`, `.data`,
  `.input_tokens`, `.output_tokens`, `.cost_usd`).
- `loop/cli.py` — a `typer` CLI skeleton (`version`, `hello` stubs to replace).
- `loop/config.py` — the only place env vars are read.
- `tests/` — a `FakeLLM` fixture and a no-network guard; the suite runs with no API key.
- `ruff.toml`, GitHub Actions CI, MIT `LICENSE`, `SKILL.md`, `CONVENTIONS.md`.

## The one rule

All model calls go through `llm()`. No business-logic module imports the `anthropic` SDK
directly. See `CONVENTIONS.md`.

## Add a command

Edit `loop/cli.py`, add an `@app.command()`. Call models via `from .llm import llm`,
then read `res.text` (or `res.data` for `json=True`).

## Config (env)

`LLM_MODEL` (default `claude-sonnet-4-6`) · `LLM_BACKEND` (`anthropic` | `ollama`) ·
`ANTHROPIC_API_KEY` · `OLLAMA_HOST` (default `http://localhost:11434`).
