# 01 — Research Loop CLI

**The generalized Karpathy autoresearch Loop for any scoreable text artifact.**
Bucket: Open-source forever · Idea Bank 1, #8 · Reused by 02, 06, 10, 12 (build this first)

---

## 1. Goal & one-shot scope

A command-line tool that takes **a text artifact** (a prompt, a summary, a query, a piece of copy — anything in a file) plus **a metric**, and runs an optimization loop: an agent repeatedly proposes a revised artifact, the metric scores it, and only improvements are kept — each as a git commit, so the run reads like a lab notebook.

**In scope (one session):** the `loop` CLI (`init`/`run`/`report`), the `Metric` protocol with three adapters (function, LLM-judge, assert), the keep-if-better git engine with patience/budget stops, a JSONL run log, and a markdown report with a score sparkline. Worked example + tests + `SKILL.md`.

**Out of scope (Phase 2):** live-evidence browser step between rounds; parallel candidate fan-out; a hosted leaderboard (that's literally the paid tier in the 3.x specs).

---

## 2. Stack & dependencies

- Python 3.11+; `anthropic` (behind the `llm()` shim); `GitPython`; `typer` or `argparse` for the CLI; `rich` (optional, nicer report); `pytest`.
- No embeddings, no vector store, no network in tests.

---

## 3. Repository layout

```
research-loop/
  pyproject.toml                 # console_scripts: loop = loop.cli:app
  README.md
  SKILL.md
  loop/
    __init__.py
    cli.py                       # init / run / report
    engine.py                    # the loop
    agent.py                     # propose() via llm()
    llm.py                       # the shim (see 00)
    gitio.py                     # branch / commit / revert / log
    metrics/
      __init__.py                # registry + spec-string parser
      base.py                    # Metric protocol
      function.py                # function:<module:fn>
      judge.py                   # judge:<rubric.md>
      assertion.py               # assert:<test.py>
    report.py                    # sparkline + commit list
    log.py                       # runs/<id>.jsonl writer/reader
  examples/
    prompt-opt/
      artifact.md                # a deliberately weak prompt
      evals.jsonl                # inputs + expected (for the function metric)
      score.py                   # function metric over evals.jsonl
      rubric.md                  # an LLM-judge rubric (alt path)
  tests/
    test_engine.py
    test_metrics.py
    test_gitio.py
    conftest.py                  # FakeLLM + tmp git repo fixtures
```

---

## 4. Interface (CLI)

- `loop init` — scaffold a `.loop/` dir + a starter `loop.toml`.
- `loop run --artifact <path> --metric <spec> [--max-rounds N] [--budget USD] [--patience K] [--model M] [--seed S]`
  - `--metric` spec strings: `function:mypkg.mod:score`, `judge:rubric.md`, `assert:tests/check.py`.
  - Creates branch `loop/<run-id>` (run-id = short timestamp+slug), runs the loop, prints progress.
- `loop report [--run <id>]` — markdown summary: best score, rounds, a score-vs-round sparkline, and the commit list (`git log` of the run branch).

`loop.toml` example:
```toml
[run]
max_rounds = 25
patience   = 5
budget_usd = 2.00
model      = "claude-sonnet-4-6"
seed       = 7
```

---

## 5. Data model

**Run log** `runs/<run-id>.jsonl`, one object per round:
```json
{"round": 3, "score": 0.72, "best_so_far": 0.72, "kept": true,
 "commit": "a1b2c3d", "rationale": "tightened the instruction; added an example",
 "tokens": 1840, "cost_usd": 0.012, "ts": "2026-06-13T10:21:04Z"}
```

**Metric protocol** (`metrics/base.py`):
```python
class Metric(Protocol):
    def score(self, artifact: str) -> tuple[float, str]:
        """Return (score in [0,1] or any float where higher is better, rationale)."""
```

---

## 6. Core logic (the engine)

`engine.py` pseudocode:
```
run(artifact_path, metric, cfg):
    repo = ensure_git_repo(cwd)
    branch = gitio.branch(f"loop/{run_id}")
    base = read(artifact_path)
    best_score, rationale = metric.score(base)      # round 0 baseline
    gitio.commit(f"loop[{run_id}] round 0 baseline score={best_score:.4f}")
    log.write(round=0, score=best_score, kept=True, ...)

    rounds_without_gain = 0
    for r in 1..cfg.max_rounds:
        if spent >= cfg.budget: break
        candidate = agent.propose(current=read(artifact_path),
                                   last_score=best_score,
                                   last_rationale=rationale,
                                   task_hint=cfg.task_hint)
        write(artifact_path, candidate)
        score, rationale = metric.score(candidate)
        if score > best_score + EPS:
            gitio.commit(f"loop[{run_id}] round {r} score={score:.4f} :: {rationale[:72]}")
            best_score = score
            rounds_without_gain = 0
            log.write(round=r, score=score, kept=True, commit=head_sha(), ...)
        else:
            gitio.revert_working_tree()              # discard the candidate
            rounds_without_gain += 1
            log.write(round=r, score=score, kept=False, ...)
        if rounds_without_gain >= cfg.patience: break
    return best_score
```

`agent.propose()` (`agent.py`): a single `llm()` call. Prompt = the current artifact + the last score + the last rationale + a task hint ("you are improving this artifact to maximize the metric; return ONLY the revised artifact, no commentary"). Full-artifact rewrite (not diffs) keeps parsing trivial. Temperature is low but nonzero so candidates vary; `--seed` is recorded for reproducibility.

**Metric adapters:**
- `function.py` — import `module:fn`, call `fn(artifact) -> float`; rationale = `""` or whatever the fn returns as a 2-tuple. The example `score.py` runs the artifact-as-prompt over `evals.jsonl` via `llm()` and returns pass-rate.
- `judge.py` — load a rubric markdown; `llm(json=True)` returns `{"score": float, "rationale": str}` against the rubric; revalidate range.
- `assertion.py` — run a pytest file; score = fraction passed.

---

## 7. Module responsibilities (signatures)

```python
# gitio.py
def ensure_repo(path) -> Repo
def branch(name: str) -> str            # create+checkout, return name
def commit(message: str) -> str         # add -A; commit; return sha
def revert_working_tree() -> None       # git checkout -- .  (discard candidate)
def log(branch: str) -> list[Commit]

# metrics/__init__.py
def build_metric(spec: str) -> Metric   # parse "kind:arg" -> adapter

# report.py
def render(run_id: str) -> str          # markdown: best, sparkline, commits
def sparkline(scores: list[float]) -> str
```

---

## 8. Testing plan (`tests/`)

- `conftest.py`: a `FakeLLM` that, on each `propose`, returns a slightly "better" canned artifact in a controlled sequence; a deterministic toy `function` metric (e.g., length-to-target or keyword-coverage) so scores are predictable; a `tmp_path` git repo fixture.
- `test_engine.py`: assert the run branch's scores are **monotonically non-decreasing**; reverted rounds leave the working tree unchanged; patience stops the loop; budget stops the loop.
- `test_metrics.py`: function/judge(mocked)/assert adapters each return a float in range; spec-string parsing.
- `test_gitio.py`: commit advances HEAD; `revert_working_tree` restores files.

---

## 9. `SKILL.md` (contents)

```
---
name: research-loop
description: Optimize any scoreable text artifact (prompt, summary, query, copy)
  via an autoresearch loop with pluggable metrics and a git audit trail.
---
# research-loop
Use when you have (a) a text artifact in a file and (b) a way to score it, and you
want it iteratively improved with only-keep-if-better discipline.
Commands: `loop init`, `loop run --artifact <f> --metric <spec>`, `loop report`.
Metric specs: function:<mod:fn> | judge:<rubric.md> | assert:<test.py>.
```

## 10. README outline
Install · Concept (the Loop, in 6 lines) · Quickstart (the prompt-opt example) · Metrics · Reading the git history · Config · Phase-2 roadmap.

---

## 11. Acceptance criteria ("Done =")
- The bundled `examples/prompt-opt` run produces a **non-decreasing** score curve and a readable `git log` with scores in messages.
- `loop report` renders a sparkline + commit list.
- Reverted rounds never alter the artifact file.
- `pytest` passes fully offline (LLM mocked).

## 12. Demo to film (45s)
Kick off a run on the deliberately weak prompt → fast-forward → `git log --oneline` showing scores climbing → `loop report` chart.

## 13. Phase 2 / roadmap
`--browser` evidence step between rounds; parallel candidates with tournament selection; export a run as a shareable HTML report; this engine is the core of the paid "Research-Loop Platform."

---

## 14. Opus kickoff prompt (paste into Claude Code)

> Build a pip-installable Python 3.11 CLI package called `research-loop` (entry point `loop`) implementing an "autoresearch" optimization loop over a single text artifact.
>
> **Conventions:** all model calls go through one `llm(prompt, *, system="", max_tokens, temperature=0.0, json=False)` shim wrapping the `anthropic` SDK (`messages.create`, model from `LLM_MODEL` env, default `claude-sonnet-4-6`, `ANTHROPIC_API_KEY` from env), with retry+backoff and a JSON-repair retry; support `LLM_BACKEND=ollama`. No business logic imports the SDK directly. Use GitPython for git.
>
> **Commands:** `init` (scaffold `.loop/` + `loop.toml`); `run --artifact <path> --metric <spec> [--max-rounds N --budget USD --patience K --model M --seed S]`; `report [--run id]`.
>
> **Metric protocol** `score(artifact) -> (float, rationale)` with adapters parsed from spec strings: `function:<module:fn>`, `judge:<rubric.md>` (uses `llm(json=True)` to return `{score, rationale}` against the rubric), `assert:<test.py>` (score = fraction of pytest cases passed).
>
> **Engine:** create branch `loop/<run-id>`. Round 0 = baseline score + commit. Each round: `agent.propose()` makes ONE `llm()` call given the current artifact + last score + last rationale and returns ONLY the revised artifact; write it; score it; if score improved beyond an epsilon, commit on the branch with the score and a truncated rationale in the message; else `git checkout -- .` to discard. Stop on max-rounds, budget, or `patience` rounds without gain. Write `runs/<id>.jsonl` (round, score, best_so_far, kept, commit, rationale, tokens, cost, ts).
>
> **report:** markdown with best score, a score-vs-round sparkline, and the run branch's commit list.
>
> **Ship:** README, `SKILL.md` (name: research-loop), and `examples/prompt-opt/` (a weak `artifact.md`, an `evals.jsonl`, a `score.py` function-metric computing pass-rate over the evals via `llm()`, and an alternative `rubric.md`). **Tests (`pytest`)** with a `FakeLLM` that returns progressively-better canned artifacts and a deterministic toy function-metric: assert scores are monotonically non-decreasing on the run branch, that reverted rounds leave the artifact unchanged, and that patience and budget both stop the loop. No network in tests.
>
> **Done =** the example run yields a non-decreasing score curve and readable git history; `report` renders the sparkline; tests pass offline.