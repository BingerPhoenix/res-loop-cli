---
name: research-loop
description: Optimize any scoreable text artifact (prompt, summary, query, copy)
  via an autoresearch loop with pluggable metrics and a git audit trail.
---

# research-loop

Use when you have (a) a text artifact in a file and (b) a way to score it, and you
want it iteratively improved with only-keep-if-better discipline.

Commands: `loop init`, `loop run --artifact <f> --metric <spec>`, `loop report`.

Metric specs: `function:<mod:fn>` | `judge:<rubric.md>` | `assert:<test.py>`.

Each round an agent proposes a full rewrite; the metric scores it; improvements are
committed on a `loop/<run-id>` branch (score in the message), the rest are reverted.
The loop stops on max-rounds, budget, or patience. `loop report` renders a score
sparkline and the commit list.

Built on the Silver Stack: all model calls go through the `llm()` shim, and the test
suite runs offline with a `FakeLLM`. Config via `LLM_MODEL` / `LLM_BACKEND` env vars.
