"""Environment-driven config. The only place env vars are read."""

import os

DEFAULT_MODEL = "claude-sonnet-4-6"


def get_model(override: str | None = None) -> str:
    return override or os.environ.get("LLM_MODEL", DEFAULT_MODEL)


def get_backend() -> str:
    return os.environ.get("LLM_BACKEND", "anthropic").lower()


def get_api_key() -> str | None:
    return os.environ.get("ANTHROPIC_API_KEY")


def get_ollama_host() -> str:
    return os.environ.get("OLLAMA_HOST", "http://localhost:11434")
