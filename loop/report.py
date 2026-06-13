"""Markdown run report: best score, a score-vs-round sparkline, and the commits."""

from __future__ import annotations

from pathlib import Path

from . import gitio, log

_BLOCKS = "▁▂▃▄▅▆▇█"


def sparkline(scores: list[float]) -> str:
    """Render a list of scores as a unicode block sparkline."""
    if not scores:
        return ""
    lo, hi = min(scores), max(scores)
    if hi == lo:
        return _BLOCKS[len(_BLOCKS) // 2] * len(scores)
    span = hi - lo
    out = []
    for s in scores:
        idx = int((s - lo) / span * (len(_BLOCKS) - 1))
        out.append(_BLOCKS[idx])
    return "".join(out)


def render(run_id: str, *, runs_root: str | Path = "runs", repo_path: str | Path = ".") -> str:
    """Build the markdown report for *run_id*."""
    records = log.read(run_id, root=runs_root)
    if not records:
        return f"# Run `{run_id}`\n\n_No run log found._\n"

    per_round = [r["score"] for r in records]
    best = max(r["best_so_far"] for r in records)
    kept = sum(1 for r in records if r["kept"])
    total_cost = sum(r.get("cost_usd", 0.0) for r in records)

    lines = [
        f"# Run `{run_id}`",
        "",
        f"- **Best score:** {best:.4f}",
        f"- **Rounds:** {len(records)}  ({kept} kept)",
        f"- **Total cost:** ${total_cost:.4f}",
        "",
        f"**Score vs. round:** `{sparkline(per_round)}`  "
        f"({per_round[0]:.3f} → {per_round[-1]:.3f})",
        "",
        "## Commits",
        "",
    ]

    branch = f"loop/{run_id}"
    try:
        repo = gitio.ensure_repo(repo_path)
        commits = gitio.GitIO(repo).log(branch)
        for c in commits:
            lines.append(f"- `{c.hexsha[:7]}` {c.message.splitlines()[0]}")
    except Exception:  # noqa: BLE001 — report should degrade gracefully without git
        lines.append("_Branch not found in this repository._")

    return "\n".join(lines) + "\n"
