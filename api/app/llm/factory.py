"""Builds the real LlmClient from settings, once per process."""

from functools import lru_cache

from anthropic import AsyncAnthropic

from app.core.settings import get_settings
from app.llm.anthropic_client import AnthropicLlmClient
from app.llm.protocol import LlmClient


@lru_cache
def get_llm_client() -> LlmClient:
    """The shared LlmClient (one SDK client and connection pool per process).

    Ready for `Depends(get_llm_client)`; tests replace it with
    `app.dependency_overrides`. Raises LlmConfigError if the configured model
    has no price.
    """
    settings = get_settings()
    sdk = AsyncAnthropic(
        api_key=settings.anthropic_api_key.get_secret_value(),
        timeout=settings.llm_timeout_seconds,
        max_retries=settings.llm_max_retries,
    )
    return AnthropicLlmClient(
        sdk, model=settings.llm_model, max_tokens=settings.llm_max_tokens
    )
