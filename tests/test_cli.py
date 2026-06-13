from typer.testing import CliRunner

from loop import __version__
from loop.cli import app

runner = CliRunner()


def test_version():
    res = runner.invoke(app, ["version"])
    assert res.exit_code == 0
    assert __version__ in res.stdout


def test_init_scaffolds_loop_toml(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(app, ["init"])
    assert res.exit_code == 0
    toml = tmp_path / ".loop" / "loop.toml"
    assert toml.exists()
    assert "max_rounds" in toml.read_text(encoding="utf-8")


def test_report_without_runs_errors(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    res = runner.invoke(app, ["report"])
    assert res.exit_code == 1
    assert "No runs found" in res.stdout
