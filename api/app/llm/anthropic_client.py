"""The Anthropic adapter: the only module that calls the Claude API (ADR-0002).

It uses `messages.create()` with a JSON-schema output format and validates the
reply itself, instead of `messages.parse()`: `parse()` validates before it
returns, so a cut-off or refused reply raises ValidationError and its
`stop_reason` is lost. Here `stop_reason` is checked first.
"""

import logging
import time
from collections.abc import Iterable
from typing import Protocol

import anthropic
from anthropic.types import Message, MessageParam, OutputConfigParam
from pydantic import BaseModel, ValidationError

from app.llm.errors import (
    LlmBusyError,
    LlmConfigError,
    LlmError,
    LlmOutputError,
    LlmRefusedError,
    LlmUnavailableError,
)
from app.llm.pricing import price_for
from app.llm.protocol import LlmResponse

logger = logging.getLogger(__name__)

# Stop reasons that mean the reply ended before the JSON was complete.
_CUT_OFF_STOP_REASONS = frozenset({"max_tokens", "model_context_window_exceeded"})


class _MessagesApi(Protocol):
    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: str,
        system: str,
        output_config: OutputConfigParam,
    ) -> Message: ...


class _AnthropicSdk(Protocol):
    """The part of `anthropic.AsyncAnthropic` this adapter uses.

    The real client matches it; tests pass a stub with the same shape.
    """

    @property
    def messages(self) -> _MessagesApi: ...


class AnthropicLlmClient:
    """LlmClient backed by the Claude API."""

    def __init__(self, sdk: _AnthropicSdk, *, model: str, max_tokens: int) -> None:
        self._sdk = sdk
        self._model = model
        self._max_tokens = max_tokens
        # Look the price up now, so an unpriced model fails at startup,
        # not after a paid call.
        self._price = price_for(model)

    async def generate[T: BaseModel](
        self, *, system: str, user: str, output_type: type[T]
    ) -> LlmResponse[T]:
        start = time.perf_counter()
        try:
            message = await self._sdk.messages.create(
                model=self._model,
                max_tokens=self._max_tokens,
                system=system,
                messages=[{"role": "user", "content": user}],
                output_config={
                    "format": {
                        "type": "json_schema",
                        "schema": anthropic.transform_schema(output_type),
                    }
                },
            )
        except anthropic.AnthropicError as exc:
            error = _map_sdk_error(exc)
            self._log_failure(error, _elapsed_ms(start))
            raise error from exc

        latency_ms = _elapsed_ms(start)
        try:
            output = _parse_output(message, output_type)
        except LlmOutputError as error:
            self._log_failure(error, latency_ms)
            raise

        usage = message.usage
        details = usage.output_tokens_details
        response = LlmResponse(
            output=output,
            model=message.model,
            stop_reason=message.stop_reason,
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            thinking_tokens=details.thinking_tokens if details is not None else None,
            latency_ms=latency_ms,
            request_id=message._request_id,
            cost_usd=self._price.cost_usd(usage.input_tokens, usage.output_tokens),
        )
        logger.info(
            "llm call ok model=%s stop_reason=%s input_tokens=%d output_tokens=%d "
            "thinking_tokens=%s latency_ms=%d cost_usd=%.6f request_id=%s",
            response.model,
            response.stop_reason,
            response.input_tokens,
            response.output_tokens,
            response.thinking_tokens,
            response.latency_ms,
            response.cost_usd,
            response.request_id,
        )
        return response

    def _log_failure(self, error: LlmError, latency_ms: int) -> None:
        """One WARNING line per failed call. Never logs prompts, replies or inputs."""
        extra = ""
        if isinstance(error, LlmRefusedError):
            extra = f" refusal_category={error.category}"
        elif isinstance(error, LlmOutputError):
            extra = f" stop_reason={error.stop_reason}"
            if error.error_count:
                extra += (
                    f" error_count={error.error_count}"
                    f" validation_errors={error.validation_errors}"
                )
        logger.warning(
            "llm call failed model=%s error=%s latency_ms=%d request_id=%s%s",
            self._model,
            type(error).__name__,
            latency_ms,
            error.request_id,
            extra,
        )


def _elapsed_ms(start: float) -> int:
    return round((time.perf_counter() - start) * 1000)


def _parse_output[T: BaseModel](message: Message, output_type: type[T]) -> T:
    """Check why the reply stopped, then validate its text against `output_type`."""
    request_id = message._request_id

    if message.stop_reason == "refusal":
        details = message.stop_details
        raise LlmRefusedError(
            "The model declined the request",
            request_id=request_id,
            category=details.category if details is not None else None,
            explanation=details.explanation if details is not None else None,
        )
    if message.stop_reason in _CUT_OFF_STOP_REASONS:
        raise LlmOutputError(
            f"The reply was cut off ({message.stop_reason})",
            request_id=request_id,
            stop_reason=message.stop_reason,
        )

    text = "".join(block.text for block in message.content if block.type == "text")
    if not text:
        raise LlmOutputError(
            "The reply had no text",
            request_id=request_id,
            stop_reason=message.stop_reason,
        )

    try:
        return output_type.model_validate_json(text)
    except ValidationError as exc:
        # `from None`: str(exc) contains the reply text, which can quote the job
        # post, and a chained cause would be printed by any traceback log.
        # Keep only error types and locations.
        summary = tuple(
            (error["type"], tuple(error["loc"]))
            for error in exc.errors(include_input=False)
        )
        raise LlmOutputError(
            f"The reply didn't match the schema: {exc.error_count()} error(s) {summary}",
            request_id=request_id,
            stop_reason=message.stop_reason,
            error_count=exc.error_count(),
            validation_errors=summary,
        ) from None


def _map_sdk_error(exc: anthropic.AnthropicError) -> LlmError:
    """Turn an SDK error into one of our families. Order matters: subclasses first."""
    request_id = exc.request_id if isinstance(exc, anthropic.APIStatusError) else None
    status = exc.status_code if isinstance(exc, anthropic.APIStatusError) else None
    message = f"Claude API call failed: {type(exc).__name__} (status {status})"

    match exc:
        # Spend caps are 429s that subclass RateLimitError, but retrying won't help.
        case (
            anthropic.EnforcedSpendLimitReachedError()
            | anthropic.ContractSpendLimitReachedError()
        ):
            return LlmConfigError(message, request_id=request_id)
        case anthropic.RateLimitError() | anthropic.OverloadedError():
            return LlmBusyError(message, request_id=request_id)
        case anthropic.APIConnectionError():  # includes APITimeoutError
            return LlmUnavailableError(message, request_id=request_id)
        case (
            anthropic.BadRequestError()
            | anthropic.AuthenticationError()
            | anthropic.PaymentRequiredError()
            | anthropic.PermissionDeniedError()
            | anthropic.NotFoundError()
        ):
            return LlmConfigError(message, request_id=request_id)
        case anthropic.APIStatusError(status_code=code) if code >= 500:
            return LlmUnavailableError(message, request_id=request_id)
        case _:
            return LlmError(message, request_id=request_id)
