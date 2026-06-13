import pytest

from loop.llm import LLMError, LLMResult, llm


def test_text_call(fake_llm):
    fake_llm(["hello there"])
    res = llm("hi")
    assert isinstance(res, LLMResult)
    assert res.text == "hello there"
    assert str(res) == "hello there"
    assert res.output_tokens > 0


def test_json_call(fake_llm):
    fake_llm(['{"score": 0.8, "rationale": "ok"}'])
    res = llm("rate this", json=True)
    assert res.data == {"score": 0.8, "rationale": "ok"}


def test_json_repair(fake_llm):
    # first reply is broken JSON; the repair retry returns valid JSON
    fake_llm(["{score: 0.8}", '{"score": 0.8}'])
    res = llm("rate", json=True)
    assert res.data == {"score": 0.8}


def test_unknown_backend(monkeypatch):
    monkeypatch.setenv("LLM_BACKEND", "nope")
    with pytest.raises(LLMError):
        llm("hi")
