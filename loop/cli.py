"""CLI entry point: `loop init` / `loop run` / `loop report` (+ `version`)."""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Annotated

import typer

from . import __version__, log
from .engine import RunConfig
from .engine import run as engine_run
from .metrics import build_metric
from .report import render as render_report

app = typer.Typer(
    no_args_is_help=True,
    add_completion=False,
    help="research-loop — optimize any scoreable text artifact with keep-if-better discipline.",
)

_STARTER_TOML = """\
[run]
max_rounds = 25
patience   = 5
budget_usd = 2.00
model      = "claude-sonnet-4-6"
seed       = 7
"""


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo(__version__)


@app.command()
def init() -> None:
    """Scaffold a `.loop/` directory with a starter `loop.toml`."""
    cfg_dir = Path(".loop")
    cfg_dir.mkdir(exist_ok=True)
    toml_path = cfg_dir / "loop.toml"
    if toml_path.exists():
        typer.echo(f"{toml_path} already exists — leaving it untouched.")
        return
    toml_path.write_text(_STARTER_TOML, encoding="utf-8")
    typer.echo(f"Wrote {toml_path}")


def _load_toml() -> dict:
    for candidate in (Path(".loop/loop.toml"), Path("loop.toml")):
        if candidate.exists():
            return tomllib.loads(candidate.read_text(encoding="utf-8")).get("run", {})
    return {}


@app.command()
def run(
    artifact: Annotated[Path, typer.Option("--artifact", help="Artifact file to optimize.")],
    metric: Annotated[
        str,
        typer.Option(
            "--metric",
            help="function:<mod:fn> | judge:<rubric.md> | assert:<test.py>",
        ),
    ],
    max_rounds: Annotated[int | None, typer.Option("--max-rounds")] = None,
    budget: Annotated[float | None, typer.Option("--budget", help="USD budget.")] = None,
    patience: Annotated[int | None, typer.Option("--patience")] = None,
    model: Annotated[str | None, typer.Option("--model")] = None,
    seed: Annotated[int | None, typer.Option("--seed")] = None,
) -> None:
    """Run the keep-if-better optimization loop on an artifact."""
    toml = _load_toml()
    cfg = RunConfig(
        max_rounds=max_rounds if max_rounds is not None else toml.get("max_rounds", 25),
        patience=patience if patience is not None else toml.get("patience", 5),
        budget_usd=budget if budget is not None else toml.get("budget_usd", 2.00),
        model=model or toml.get("model"),
        seed=seed if seed is not None else toml.get("seed", 7),
    )
    metric_obj = build_metric(metric, model=cfg.model)

    def progress(rec: dict) -> None:
        mark = "✓ keep" if rec["kept"] else "· drop"
        typer.echo(
            f"  round {rec['round']:>3}  score={rec['score']:.4f}  "
            f"best={rec['best_so_far']:.4f}  {mark}"
        )

    typer.echo(f"Optimizing {artifact} with metric {metric!r}")
    result = engine_run(artifact, metric_obj, cfg, progress=progress)
    typer.echo(
        f"\nDone — branch {result.branch}  best={result.best_score:.4f}  "
        f"stop={result.stop_reason}  spent=${result.spent_usd:.4f}"
    )
    typer.echo(f"Report: loop report --run {result.run_id}")


@app.command()
def report(
    run: Annotated[str | None, typer.Option("--run", help="Run id (default: latest).")] = None,
) -> None:
    """Render a markdown report (best score, sparkline, commit list) for a run."""
    run_id = run or log.latest_run_id()
    if not run_id:
        typer.echo("No runs found.")
        raise typer.Exit(1)
    typer.echo(render_report(run_id))


if __name__ == "__main__":
    app()
