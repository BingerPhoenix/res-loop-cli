from typer.testing import CliRunner

from loop import __version__
from loop.cli import app

runner = CliRunner()


def test_version():
    res = runner.invoke(app, ["version"])
    assert res.exit_code == 0
    assert __version__ in res.stdout


def test_hello():
    res = runner.invoke(app, ["hello", "--name", "silver"])
    assert res.exit_code == 0
    assert "silver" in res.stdout
