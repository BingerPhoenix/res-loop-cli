import json

import pytest

from loop.metrics import (
    AssertionMetric,
    FunctionMetric,
    JudgeMetric,
    build_metric,
)

# --- spec-string parsing ---

def test_build_metric_dispatch(tmp_path):
    rubric = tmp_path / "r.md"
    rubric.write_text("score it", encoding="utf-8")
    check = tmp_path / "check.py"
    check.write_text("def test_ok():\n    assert True\n", encoding="utf-8")

    fn_file = tmp_path / "m.py"
    fn_file.write_text("def score(a):\n    return 0.5\n", encoding="utf-8")

    assert isinstance(build_metric(f"function:{fn_file}:score"), FunctionMetric)
    assert isinstance(build_metric(f"judge:{rubric}"), JudgeMetric)
    assert isinstance(build_metric(f"assert:{check}"), AssertionMetric)


@pytest.mark.parametrize("spec", ["", "function", "bogus:thing", "function:"])
def test_build_metric_rejects_bad_specs(spec):
    with pytest.raises(ValueError):
        build_metric(spec)


# --- the three adapters return a float in range ---

def test_function_metric_float(tmp_path):
    mod = tmp_path / "m.py"
    mod.write_text(
        "def plain(a):\n    return 0.3\n"
        "def tupled(a):\n    return 0.8, 'because'\n",
        encoding="utf-8",
    )
    plain = FunctionMetric(f"{mod}:plain")
    score, rationale = plain.score("x")
    assert isinstance(score, float) and 0.0 <= score <= 1.0
    assert rationale == ""

    tupled = FunctionMetric(f"{mod}:tupled")
    score, rationale = tupled.score("x")
    assert score == pytest.approx(0.8)
    assert rationale == "because"


def test_judge_metric_float_and_clamped(tmp_path, fake_llm):
    rubric = tmp_path / "r.md"
    rubric.write_text("score it", encoding="utf-8")
    fake_llm([json.dumps({"score": 1.7, "rationale": "great"})])

    metric = JudgeMetric(str(rubric))
    score, rationale = metric.score("artifact")
    assert isinstance(score, float) and 0.0 <= score <= 1.0
    assert score == 1.0  # clamped from 1.7
    assert rationale == "great"
    assert metric.last_cost_usd >= 0.0


def test_assertion_metric_fraction(tmp_path):
    check = tmp_path / "check.py"
    check.write_text(
        "def test_pass():\n    assert True\n"
        "def test_fail():\n    assert False\n",
        encoding="utf-8",
    )
    metric = AssertionMetric(str(check))
    score, rationale = metric.score("ignored")
    assert isinstance(score, float) and 0.0 <= score <= 1.0
    assert score == pytest.approx(0.5)
