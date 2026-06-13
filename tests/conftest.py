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
