"""Tests for the Anthropic adapter, with a stub in place of the SDK client.

No network and no API key: the stub returns real `anthropic.types.Message`
objects or raises real SDK errors. This is the one test file that imports
`anthropic`, because it has to build SDK objects.
"""

import logging
import traceback
from collections.abc import Iterable
from typing import Any

import anthropic
import httpx2
import pytest
from anthropic.types import Message, MessageParam, OutputConfigParam
from pydantic import BaseModel

from app.llm.anthropic_client import AnthropicLlmClient
from app.llm.errors import (
    LlmBusyError,
    LlmConfigError,
    LlmError,
    LlmOutputError,
    LlmRefusedError,
    LlmUnavailableError,
)

MODEL = "claude-sonnet-5-5"
MAX_TOKENS = 4000
REQUEST_ID = "req_test_123"
# Put in the prompt and in bad replies; must never reach a log or an error message.
SENTINEL = "SENTINEL-POST-TEXT-7f3a"
SYSTEM = f"You extract facts from job posts. {SENTINEL}"
USER = f'{{"company": "Made-up Labs", "text": "{SENTINEL}"}}'
VALID_REPLY = '{"role_title": "Platform Engineer", "seniority": "senior"}'
LOGGER = "app.llm.anthropic_client"


class JobSummary(BaseModel):
    role_title: str
    seniority: str


class StubMessages:
    """Same shape as `AsyncAnthropic().messages.create`, so mypy checks the match."""

    def __init__(self, outcome: Message | Exception) -> None:
        self.outcome = outcome
        self.calls: list[dict[str, Any]] = []

    async def create(
        self,
        *,
        max_tokens: int,
        messages: Iterable[MessageParam],
        model: str,
        system: str,
        output_config: OutputConfigParam,
    ) -> Message:
        self.calls.append(
            {
                "max_tokens": max_tokens,
                "messages": list(messages),
                "model": model,
                "system": system,
                "output_config": output_config,
            }
        )
        if isinstance(self.outcome, Exception):
            raise self.outcome
        return self.outcome


class StubSdk:
    def __init__(self, outcome: Message | Exception) -> None:
        self.messages = StubMessages(outcome)


def _message(
    *,
    text: str | None = VALID_REPLY,
    stop_reason: str = "end_turn",
    stop_details: dict[str, Any] | None = None,
    thinking_tokens: int | None = 120,
) -> Message:
    usage: dict[str, Any] = {"input_tokens": 1200, "output_tokens": 300}
    if thinking_tokens is not None:
        usage["output_tokens_details"] = {"thinking_tokens": thinking_tokens}
    message = Message.model_validate(
        {
            "id": "msg_test",
            "type": "message",
            "role": "assistant",
            "model": MODEL,
            "content": [] if text is None else [{"type": "text", "text": text}],
            "stop_reason": stop_reason,
            "stop_details": stop_details,
            "stop_sequence": None,
            "usage": usage,
        }
    )
    # The SDK sets this from the `request-id` header on real responses.
    message._request_id = REQUEST_ID
    return message


def _client(outcome: Message | Exception) -> tuple[AnthropicLlmClient, StubSdk]:
    sdk = StubSdk(outcome)
    return AnthropicLlmClient(sdk, model=MODEL, max_tokens=MAX_TOKENS), sdk


async def _generate(client: AnthropicLlmClient) -> Any:
    return await client.generate(system=SYSTEM, user=USER, output_type=JobSummary)


def _logged_text(caplog: pytest.LogCaptureFixture) -> str:
    return "\n".join(record.getMessage() for record in caplog.records)


# --- success -----------------------------------------------------------------


@pytest.mark.anyio
async def test_success_maps_every_field() -> None:
    client, _ = _client(_message())

    result = await client.generate(system=SYSTEM, user=USER, output_type=JobSummary)

    assert result.output == JobSummary(
        role_title="Platform Engineer", seniority="senior"
    )
    assert result.model == MODEL
    assert result.stop_reason == "end_turn"
    assert result.input_tokens == 1200
    assert result.output_tokens == 300
    assert result.thinking_tokens == 120
    assert result.request_id == REQUEST_ID
    assert result.latency_ms >= 0
    # Sonnet 5.5: $2 in, $10 out per MTok. Thinking is inside output_tokens,
    # so the 120 thinking tokens must not be added again.
    assert result.cost_usd == pytest.approx(1200 * 2 / 1e6 + 300 * 10 / 1e6)


@pytest.mark.anyio
async def test_request_sends_one_user_message_and_the_schema() -> None:
    client, sdk = _client(_message())

    await _generate(client)

    assert sdk.messages.calls == [
        {
            "max_tokens": MAX_TOKENS,
            "messages": [{"role": "user", "content": USER}],
            "model": MODEL,
            "system": SYSTEM,
            "output_config": {
                "format": {
                    "type": "json_schema",
                    "schema": anthropic.transform_schema(JobSummary),
                }
            },
        }
    ]


@pytest.mark.anyio
async def test_thinking_tokens_none_when_not_reported() -> None:
    client, _ = _client(_message(thinking_tokens=None))

    result = await _generate(client)

    assert result.thinking_tokens is None


@pytest.mark.anyio
async def test_success_logs_one_line_without_prompt_text(
    caplog: pytest.LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    client, _ = _client(_message())

    await _generate(client)

    assert len(caplog.records) == 1
    line = caplog.records[0].getMessage()
    assert caplog.records[0].levelno == logging.INFO
    assert f"model={MODEL}" in line
    assert f"request_id={REQUEST_ID}" in line
    assert "cost_usd=" in line
    assert SENTINEL not in line


# --- unusable replies ----------------------------------------------------------


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("stop_details", "category", "explanation"),
    [
        (
            {"type": "refusal", "category": "cyber", "explanation": "Made-up reason."},
            "cyber",
            "Made-up reason.",
        ),
        (None, None, None),
    ],
    ids=["with-details", "without-details"],
)
async def test_refusal_raises_refused_error(
    caplog: pytest.LogCaptureFixture,
    stop_details: dict[str, Any] | None,
    category: str | None,
    explanation: str | None,
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    # A refusal can stop mid-JSON; it must still be reported as a refusal.
    client, _ = _client(
        _message(
            text=f'{{"role_title": "{SENTINEL}',
            stop_reason="refusal",
            stop_details=stop_details,
        )
    )

    with pytest.raises(LlmRefusedError) as exc_info:
        await _generate(client)

    error = exc_info.value
    assert isinstance(error, LlmOutputError)
    assert error.stop_reason == "refusal"
    assert error.category == category
    assert error.explanation == explanation
    assert error.request_id == REQUEST_ID
    assert f"refusal_category={category}" in _logged_text(caplog)
    assert SENTINEL not in _logged_text(caplog)


@pytest.mark.anyio
@pytest.mark.parametrize("stop_reason", ["max_tokens", "model_context_window_exceeded"])
async def test_cut_off_reply_raises_output_error(stop_reason: str) -> None:
    client, _ = _client(
        _message(text='{"role_title": "Platform Eng', stop_reason=stop_reason)
    )

    with pytest.raises(LlmOutputError) as exc_info:
        await _generate(client)

    error = exc_info.value
    assert type(error) is LlmOutputError
    assert error.stop_reason == stop_reason
    assert error.error_count == 0
    assert error.validation_errors == ()


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f'{{"role_title": "{SENTINEL}', (("json_invalid", ()),)),
        (f'{{"role_title": "{SENTINEL}"}}', (("missing", ("seniority",)),)),
    ],
    ids=["invalid-json", "missing-field"],
)
async def test_invalid_reply_raises_output_error_without_the_text(
    caplog: pytest.LogCaptureFixture,
    text: str,
    expected: tuple[tuple[str, tuple[str | int, ...]], ...],
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    client, _ = _client(_message(text=text))

    with pytest.raises(LlmOutputError) as exc_info:
        await _generate(client)

    error = exc_info.value
    assert error.error_count == len(expected)
    assert error.validation_errors == expected
    assert error.request_id == REQUEST_ID
    # `from None`: no cause, and tracebacks skip the ValidationError context...
    assert error.__cause__ is None
    assert error.__suppress_context__ is True
    # ...which matters, because that context does contain the reply text.
    assert SENTINEL in str(error.__context__)
    assert SENTINEL not in str(error)
    assert SENTINEL not in "".join(traceback.format_exception(error))
    # One WARNING line with the safe summary, and no reply text.
    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.WARNING
    assert f"validation_errors={expected}" in _logged_text(caplog)
    assert SENTINEL not in _logged_text(caplog)


@pytest.mark.anyio
async def test_reply_without_text_raises_output_error() -> None:
    client, _ = _client(_message(text=None))

    with pytest.raises(LlmOutputError) as exc_info:
        await _generate(client)

    assert exc_info.value.stop_reason == "end_turn"


# --- SDK errors ------------------------------------------------------------------

_REQUEST = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")


def _status_error(
    error_class: type[anthropic.APIStatusError], status: int
) -> anthropic.APIStatusError:
    response = httpx2.Response(
        status, request=_REQUEST, headers={"request-id": "req_error"}
    )
    return error_class(f"{status} made-up error", response=response, body=None)


SDK_ERROR_CASES: list[tuple[anthropic.AnthropicError, type[LlmError]]] = [
    (_status_error(anthropic.RateLimitError, 429), LlmBusyError),
    (_status_error(anthropic.OverloadedError, 529), LlmBusyError),
    (_status_error(anthropic.EnforcedSpendLimitReachedError, 429), LlmConfigError),
    (_status_error(anthropic.ContractSpendLimitReachedError, 429), LlmConfigError),
    (_status_error(anthropic.PaymentRequiredError, 402), LlmConfigError),
    (_status_error(anthropic.BadRequestError, 400), LlmConfigError),
    (_status_error(anthropic.AuthenticationError, 401), LlmConfigError),
    (_status_error(anthropic.PermissionDeniedError, 403), LlmConfigError),
    (_status_error(anthropic.NotFoundError, 404), LlmConfigError),
    (_status_error(anthropic.InternalServerError, 500), LlmUnavailableError),
    (_status_error(anthropic.ServiceUnavailableError, 503), LlmUnavailableError),
    (anthropic.APIConnectionError(request=_REQUEST), LlmUnavailableError),
    (anthropic.APITimeoutError(request=_REQUEST), LlmUnavailableError),
    (_status_error(anthropic.ConflictError, 409), LlmError),
]


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("sdk_error", "expected"),
    SDK_ERROR_CASES,
    ids=[type(sdk_error).__name__ for sdk_error, _ in SDK_ERROR_CASES],
)
async def test_sdk_errors_map_to_our_families(
    caplog: pytest.LogCaptureFixture,
    sdk_error: anthropic.AnthropicError,
    expected: type[LlmError],
) -> None:
    caplog.set_level(logging.INFO, logger=LOGGER)
    client, _ = _client(sdk_error)

    with pytest.raises(LlmError) as exc_info:
        await _generate(client)

    error = exc_info.value
    assert type(error) is expected
    assert error.__cause__ is sdk_error
    if isinstance(sdk_error, anthropic.APIStatusError):
        assert error.request_id == "req_error"
    assert len(caplog.records) == 1
    assert caplog.records[0].levelno == logging.WARNING
    assert f"error={expected.__name__}" in caplog.records[0].getMessage()
    assert SENTINEL not in _logged_text(caplog)
