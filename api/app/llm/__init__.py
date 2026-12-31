"""The LLM layer: all access to Claude goes through `LlmClient` (ADR-0002)."""

from app.llm.errors import (
    LlmBusyError,
    LlmConfigError,
    LlmError,
    LlmOutputError,
    LlmRefusedError,
    LlmUnavailableError,
)
from app.llm.factory import get_llm_client
from app.llm.protocol import LlmClient, LlmResponse

__all__ = [
    "LlmBusyError",
    "LlmClient",
    "LlmConfigError",
    "LlmError",
    "LlmOutputError",
    "LlmRefusedError",
    "LlmResponse",
    "LlmUnavailableError",
    "get_llm_client",
]
