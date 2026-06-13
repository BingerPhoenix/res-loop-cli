"""The keep-if-better loop.

Round 0 scores the baseline and commits it. Each subsequent round proposes a
full rewrite, scores it, and *only commits if it beat the best so far*; otherwise
the working tree is reverted so the artifact file is untouched. The loop stops on
``max_rounds``, ``budget_usd``, or ``patience`` rounds without a gain — whichever
comes first. Because only improvements are committed, the branch's score sequence
is monotonically non-decreasing by construction.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from . import agent, gitio, log
from .metrics.base import Metric

EPS = 1e-9


@dataclass
class RunConfig:
    max_rounds: int = 25
    patience: int = 5
    budget_usd: float = 2.00
    model: str | None = None
    seed: int = 7
    task_hint: str = ""
    eps: float = EPS


@dataclass
class RunResult:
    run_id: str
    branch: str
    best_score: float
    scores: list[float]  # kept scores, including the round-0 baseline (non-decreasing)
    records: list[dict] = field(default_factory=list)
    stop_reason: str = "max_rounds"
    spent_usd: float = 0.0


def make_run_id(slug: str = "run", now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    safe = "".join(c if c.isalnum() else "-" for c in slug).strip("-") or "run"
    return f"{now:%Y%m%d-%H%M%S}-{safe}"


def _now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(
    artifact_path: str | Path,
    metric: Metric,
    cfg: RunConfig | None = None,
    *,
    run_id: str | None = None,
    runs_root: str | Path = "runs",
    repo_path: str | Path = ".",
    progress: Callable[[dict], None] | None = None,
) -> RunResult:
    cfg = cfg or RunConfig()
    artifact_path = Path(artifact_path)
    run_id = run_id or make_run_id(artifact_path.stem)

    repo = gitio.ensure_repo(repo_path)
    git = gitio.GitIO(repo)
    branch = git.branch(f"loop/{run_id}")
    rel = artifact_path.name if artifact_path.parent == Path(repo_path) else str(artifact_path)

    def emit(rec: dict) -> None:
        log.write(run_id, rec, root=runs_root)
        if progress:
            progress(rec)

    # --- round 0: baseline ---
    base = artifact_path.read_text(encoding="utf-8")
    best_score, rationale = metric.score(base)
    spent = float(getattr(metric, "last_cost_usd", 0.0))
    sha = git.commit(f"loop[{run_id}] round 0 baseline score={best_score:.4f}", paths=[rel])
    scores = [best_score]
    records: list[dict] = []
    rec = {
        "round": 0, "score": best_score, "best_so_far": best_score, "kept": True,
        "commit": sha, "rationale": rationale, "tokens": 0, "cost_usd": round(spent, 6),
        "ts": _now_iso(),
    }
    records.append(rec)
    emit(rec)

    rounds_without_gain = 0
    stop_reason = "max_rounds"

    for r in range(1, cfg.max_rounds + 1):
        if spent >= cfg.budget_usd:
            stop_reason = "budget"
            break

        current = artifact_path.read_text(encoding="utf-8")
        proposal = agent.propose(
            current=current, last_score=best_score, last_rationale=rationale,
            task_hint=cfg.task_hint, model=cfg.model, seed=cfg.seed,
        )
        spent += proposal.cost_usd
        artifact_path.write_text(proposal.text, encoding="utf-8")
        score, rationale_r = metric.score(proposal.text)
        spent += float(getattr(metric, "last_cost_usd", 0.0))
        tokens = proposal.input_tokens + proposal.output_tokens

        if score > best_score + cfg.eps:
            msg = f"loop[{run_id}] round {r} score={score:.4f} :: {rationale_r[:72]}"
            sha = git.commit(msg, paths=[rel])
            best_score = score
            rationale = rationale_r
            rounds_without_gain = 0
            scores.append(score)
            kept, commit = True, sha
        else:
            git.revert_working_tree(paths=[rel])
            rounds_without_gain += 1
            kept, commit = False, None

        rec = {
            "round": r, "score": score, "best_so_far": best_score, "kept": kept,
            "commit": commit, "rationale": rationale_r, "tokens": tokens,
            "cost_usd": round(proposal.cost_usd, 6), "ts": _now_iso(),
        }
        records.append(rec)
        emit(rec)

        if rounds_without_gain >= cfg.patience:
            stop_reason = "patience"
            break

    return RunResult(
        run_id=run_id, branch=branch, best_score=best_score, scores=scores,
        records=records, stop_reason=stop_reason, spent_usd=round(spent, 6),
    )
