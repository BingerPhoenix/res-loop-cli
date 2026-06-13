import re

from conftest import KeywordMetric, LengthMetric

from loop import gitio, report
from loop.engine import RunConfig, run

_SCORE = re.compile(r"score=([0-9.]+)")


def _branch_scores(repo_path, branch):
    """Scores parsed from the run branch's commit messages, oldest → newest."""
    git = gitio.GitIO(gitio.ensure_repo(repo_path))
    msgs = [c.message for c in git.log(branch)]
    scores = [float(_SCORE.search(m).group(1)) for m in reversed(msgs) if _SCORE.search(m)]
    return scores


def test_branch_scores_monotonically_non_decreasing(workspace, fake_llm):
    repo_path, artifact, runs_root = workspace("start")
    fake_llm(["alpha", "alpha beta", "alpha beta gamma", "alpha beta gamma delta"])
    metric = KeywordMetric(["alpha", "beta", "gamma", "delta"])
    cfg = RunConfig(max_rounds=4, patience=10, budget_usd=10.0)

    result = run(artifact, metric, cfg, repo_path=repo_path, runs_root=runs_root)

    assert result.stop_reason == "max_rounds"
    assert result.scores == sorted(result.scores)
    branch_scores = _branch_scores(repo_path, result.branch)
    assert branch_scores == sorted(branch_scores)
    assert branch_scores == result.scores  # every kept round is exactly one commit


def test_reverted_round_leaves_artifact_unchanged(workspace, fake_llm):
    repo_path, artifact, runs_root = workspace("alpha beta gamma delta")
    fake_llm(["alpha"])  # strictly worse → must be reverted
    metric = KeywordMetric(["alpha", "beta", "gamma", "delta"])
    cfg = RunConfig(max_rounds=1, patience=10, budget_usd=10.0)

    result = run(artifact, metric, cfg, repo_path=repo_path, runs_root=runs_root)

    assert artifact.read_text(encoding="utf-8") == "alpha beta gamma delta"
    assert result.records[-1]["kept"] is False
    # only the baseline was committed
    assert len(gitio.GitIO(gitio.ensure_repo(repo_path)).log(result.branch)) == 1


def test_patience_stops_the_loop(workspace, fake_llm):
    repo_path, artifact, runs_root = workspace("start")
    fake_llm(["alpha", "alpha", "alpha"])  # one gain, then two flat rounds
    metric = KeywordMetric(["alpha", "beta", "gamma", "delta"])
    cfg = RunConfig(max_rounds=10, patience=2, budget_usd=10.0)

    result = run(artifact, metric, cfg, repo_path=repo_path, runs_root=runs_root)

    assert result.stop_reason == "patience"
    # round 0 baseline + round 1 (kept) + 2 flat rounds = 4 records
    assert len(result.records) == 4


def test_budget_stops_the_loop(workspace, fake_llm):
    repo_path, artifact, runs_root = workspace("w")
    fake_llm([" ".join(["word"] * (60 * k)) for k in range(1, 40)])  # ever-longer, always better
    metric = LengthMetric()
    cfg = RunConfig(max_rounds=50, patience=50, budget_usd=0.002)

    result = run(artifact, metric, cfg, repo_path=repo_path, runs_root=runs_root)

    assert result.stop_reason == "budget"
    assert result.spent_usd >= cfg.budget_usd
    assert len(result.records) < cfg.max_rounds  # stopped early


def test_report_renders_sparkline_and_commits(workspace, fake_llm):
    repo_path, artifact, runs_root = workspace("start")
    fake_llm(["alpha", "alpha beta", "alpha beta gamma"])
    metric = KeywordMetric(["alpha", "beta", "gamma", "delta"])
    cfg = RunConfig(max_rounds=3, patience=10, budget_usd=10.0)

    result = run(artifact, metric, cfg, repo_path=repo_path, runs_root=runs_root)
    md = report.render(result.run_id, runs_root=runs_root, repo_path=repo_path)

    assert "Best score" in md
    assert any(block in md for block in "▁▂▃▄▅▆▇█")  # a sparkline rendered
    assert "## Commits" in md
    assert f"loop[{result.run_id}] round 0 baseline" in md
