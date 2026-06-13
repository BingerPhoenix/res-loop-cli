# research-loop

**The generalized Karpathy autoresearch loop for any scoreable text artifact.**

Give it a text artifact (a prompt, a summary, a query, a piece of copy — anything in
a file) plus a metric, and it runs an optimization loop: an agent repeatedly proposes
a revised artifact, the metric scores it, and **only improvements are kept** — each as
a git commit, so the run reads like a lab notebook.

## Install

```bash
pip install -e ".[dev]"
export ANTHROPIC_API_KEY=sk-...          # or LLM_BACKEND=ollama for local models
```

## The Loop (in 6 lines)

```
round 0: score the baseline, commit it
each round: agent proposes a full rewrite → metric scores it
  improved?  commit on loop/<run-id> with the score in the message
  worse?     git checkout -- <artifact>   (discard the candidate, file untouched)
stop on: max-rounds | budget | patience rounds without a gain
```

Because only improvements are committed, the branch's score sequence is
**monotonically non-decreasing by construction**.

## Quickstart (the bundled example)

```bash
loop init                                  # writes .loop/loop.toml
cd examples/prompt-opt
loop run --artifact artifact.md --metric function:score.py:score --max-rounds 10
loop report                                # best score, sparkline, commit list
git log --oneline                          # the scores climbing, round by round
```

`examples/prompt-opt/` ships a deliberately weak `artifact.md` (a system prompt), an
`evals.jsonl`, a `score.py` function-metric that computes pass-rate over the evals via
the `llm()` shim, and an alternative `rubric.md` for the judge metric.

## Metrics

A metric is anything satisfying `score(artifact) -> (float, rationale)` (higher is
better). Pick one with a `--metric` spec string:

| Spec | Meaning |
| --- | --- |
| `function:<module:fn>` | A Python callable returning `float` or `(float, str)`. Module may be a dotted import path or a `.py` file path. |
| `judge:<rubric.md>` | An LLM judge: one `llm(json=True)` call scoring the artifact against the rubric, returning `{score, rationale}` (clamped to `[0,1]`). |
| `assert:<test.py>` | Runs a pytest file; score = fraction of cases that pass. |

## Reading the git history

The run lives on branch `loop/<run-id>`. Each kept round is one commit:

```
loop[20260613-1713-artifact] round 4 score=0.8750 :: 7/8 quality cues
loop[20260613-1713-artifact] round 3 score=0.6250 :: 5/8 quality cues
...
loop[20260613-1713-artifact] round 0 baseline score=0.0000
```

`loop report` renders the same thing plus a sparkline (`▁▂▄▆█`). The machine-readable
twin is `runs/<run-id>.jsonl` — one object per round (score, best-so-far, kept, commit,
rationale, tokens, cost, ts), including the reverted rounds the git history omits.

## Config

`loop init` scaffolds `.loop/loop.toml`; CLI flags override it:

```toml
[run]
max_rounds = 25
patience   = 5
budget_usd = 2.00
model      = "claude-sonnet-4-6"
seed       = 7
```

Env (read only in `loop/config.py`): `LLM_MODEL` (default `claude-sonnet-4-6`) ·
`LLM_BACKEND` (`anthropic` | `ollama`) · `ANTHROPIC_API_KEY` · `OLLAMA_HOST`.

All model calls go through the `llm()` shim — no business-logic module imports the
`anthropic` SDK directly. Tests run fully offline with a `FakeLLM` (`make test`).

## Phase-2 roadmap

`--browser` live-evidence step between rounds · parallel candidates with tournament
selection · export a run as a shareable HTML report. This engine is the core of the
paid Research-Loop Platform.
