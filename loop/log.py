"""The run log: one JSON object per round, appended to ``runs/<run-id>.jsonl``.

This is the machine-readable twin of the git history — it records every round
(kept *and* reverted), with score, best-so-far, tokens, cost, and timestamp.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def path_for(run_id: str, root: str | Path = "runs") -> Path:
    return Path(root) / f"{run_id}.jsonl"


def write(run_id: str, record: dict[str, Any], root: str | Path = "runs") -> None:
    """Append one round record as a JSON line."""
    p = path_for(run_id, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record) + "\n")


def read(run_id: str, root: str | Path = "runs") -> list[dict[str, Any]]:
    """Read all round records for *run_id* (empty list if the run is unknown)."""
    p = path_for(run_id, root)
    if not p.exists():
        return []
    out: list[dict[str, Any]] = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def latest_run_id(root: str | Path = "runs") -> str | None:
    """Return the most recently modified run id under *root*, or None."""
    d = Path(root)
    if not d.exists():
        return None
    files = sorted(d.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    return files[-1].stem if files else None
