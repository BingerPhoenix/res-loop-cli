"""CLI entry point. Replace the stub commands with your tool's commands."""

import typer

from . import __version__

app = typer.Typer(
    no_args_is_help=True, add_completion=False, help="A CLI built on the Silver Stack."
)


@app.command()
def version() -> None:
    """Print the version."""
    typer.echo(__version__)


@app.command()
def hello(name: str = "world") -> None:
    """Example command - replace me."""
    typer.echo(f"hello, {name}")


if __name__ == "__main__":
    app()
