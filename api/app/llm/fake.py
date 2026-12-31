"""A fake LlmClient for tests: no network, no API key, no cost."""

from dataclasses import dataclass
from typing import Any, cast

from pydantic import BaseModel

from app.llm.errors import LlmError
from app.llm.protocol import LlmResponse


@dataclass(frozen=True, kw_only=True)
class FakeLlmCall:
    """What one `generate` call received."""

    system: str
    user: str
    output_type: type[BaseModel]


class FakeLlmClient:
    """Returns a prepared response, or raises a prepared error, on every call.

    Each call is recorded in `calls`, so tests can check what was sent.
    """

    def __init__(self, outcome: LlmResponse[Any] | LlmError) -> None:
        self._outcome = outcome
        self.calls: list[FakeLlmCall] = []

    async def generate[T: BaseModel](
        self, *, system: str, user: str, output_type: type[T]
    ) -> LlmResponse[T]:
        self.calls.append(
            FakeLlmCall(system=system, user=user, output_type=output_type)
        )
        if isinstance(self._outcome, LlmError):
            raise self._outcome
        if not isinstance(self._outcome.output, output_type):
            raise TypeError(
                f"FakeLlmClient was prepared with a {type(self._outcome.output).__name__} "
                f"output, but the call asked for {output_type.__name__}"
            )
        return cast(LlmResponse[T], self._outcome)
