"""Test fixtures enforcing the Silver Stack conventions: offline, mockable model calls."""

import socket

import pytest

from loop import llm as llm_mod


class FakeLLM:
    """Scripted backend. `replies` is a list of strings (or callables taking the prompt)."""

    def __init__(self, replies):
        self._replies = list(replies)
        self.calls = []

    def __call__(self, prompt, system, max_tokens, temperature, model):
        self.calls.append({"prompt": prompt, "system": system, "model": model})
        r = self._replies.pop(0) if self._replies else ""
        text = r(prompt) if callable(r) else r
        return text, len(prompt.split()), len(str(text).split())


@pytest.fixture
def fake_llm(monkeypatch):
    """Install a scripted FakeLLM as the active backend; returns an installer."""

    def install(replies):
        fake = FakeLLM(replies)
        monkeypatch.setitem(llm_mod._BACKENDS, "anthropic", fake)
        monkeypatch.setenv("LLM_BACKEND", "anthropic")
        return fake

    return install


@pytest.fixture(autouse=True)
def _no_network(monkeypatch):
    """Enforce the no-network-in-tests rule by blocking outbound socket connections."""

    def guard(*args, **kwargs):
        raise RuntimeError("network access is not allowed in tests")

    monkeypatch.setattr(socket.socket, "connect", guard)


class KeywordMetric:
    """Deterministic toy metric: fraction of target keywords present (in [0, 1])."""

    def __init__(self, keywords):
        self.keywords = keywords
        self.last_cost_usd = 0.0

    def score(self, artifact):
        a = artifact.lower()
        hits = sum(1 for k in self.keywords if k.lower() in a)
        return hits / len(self.keywords), f"{hits}/{len(self.keywords)} keywords"


class LengthMetric:
    """Deterministic toy metric: word count (higher is better, unbounded)."""

    def __init__(self):
        self.last_cost_usd = 0.0

    def score(self, artifact):
        n = len(artifact.split())
        return float(n), f"{n} words"


@pytest.fixture
def workspace(tmp_path):
    """A tmp dir with a baseline artifact; returns (repo_path, artifact_path, runs_root)."""

    def make(baseline="start"):
        artifact = tmp_path / "artifact.md"
        artifact.write_text(baseline, encoding="utf-8")
        return tmp_path, artifact, tmp_path / "runs"

    return make
