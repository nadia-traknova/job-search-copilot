from collections.abc import Iterator

import pytest

from app.core.settings import get_settings
from app.llm.anthropic_client import AnthropicLlmClient
from app.llm.errors import LlmConfigError
from app.llm.factory import get_llm_client


@pytest.fixture(autouse=True)
def fresh_caches(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    """Fake env vars (they win over api/.env) and no cached settings or client."""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key-not-real")
    monkeypatch.setenv("LLM_MODEL", "claude-sonnet-5-5")
    get_settings.cache_clear()
    get_llm_client.cache_clear()
    yield
    get_settings.cache_clear()
    get_llm_client.cache_clear()


def test_builds_one_shared_anthropic_client() -> None:
    client = get_llm_client()

    assert isinstance(client, AnthropicLlmClient)
    assert get_llm_client() is client


def test_unpriced_model_fails_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_MODEL", "claude-haiku-5-5")

    with pytest.raises(LlmConfigError, match="claude-haiku-5-5"):
        get_llm_client()
