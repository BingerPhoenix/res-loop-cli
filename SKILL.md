---
name: <tool-name>
description: <one line — what scoreable or automatable thing this CLI does, and when to use it>
---

# <tool-name>

Use when <trigger condition>.

Commands: `<tool> <command> [options]`

Built on the Silver Stack: all model calls go through the `llm()` shim, and the test
suite runs offline with a `FakeLLM`. Config via `LLM_MODEL` / `LLM_BACKEND` env vars.
