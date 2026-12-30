"""What services depend on: the LlmClient protocol and its response type."""

from dataclasses import dataclass
from typing import Protocol

from pydantic import BaseModel


@dataclass(frozen=True, kw_only=True)
class LlmResponse[T: BaseModel]:
    """A validated reply plus what the call cost, for logging and storing."""

    output: T
    model: str
    stop_reason: str | None
    input_tokens: int
    output_tokens: int  # includes thinking tokens
    thinking_tokens: int | None  # None when the API doesn't report it
    latency_ms: int
    request_id: str | None
    cost_usd: float


class LlmClient(Protocol):
    """Anything that can turn a prompt into a validated `output_type` instance.

    The Anthropic adapter is the real one; tests use the fake client.
    """

    async def generate[T: BaseModel](
        self, *, system: str, user: str, output_type: type[T]
    ) -> LlmResponse[T]:
        """Send one system prompt and one user message; return the parsed reply.

        Raises an LlmError subclass (see app/llm/errors.py) on failure.
        """
        ...
