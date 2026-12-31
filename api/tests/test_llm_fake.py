import pytest
from pydantic import BaseModel

from app.llm.errors import LlmBusyError
from app.llm.fake import FakeLlmCall, FakeLlmClient
from app.llm.protocol import LlmClient, LlmResponse


class JobSummary(BaseModel):
    role_title: str


class OtherModel(BaseModel):
    name: str


def _response() -> LlmResponse[JobSummary]:
    return LlmResponse(
        output=JobSummary(role_title="Platform Engineer"),
        model="claude-sonnet-5-5",
        stop_reason="end_turn",
        input_tokens=100,
        output_tokens=50,
        thinking_tokens=None,
        latency_ms=12,
        request_id="req_fake",
        cost_usd=0.0007,
    )


@pytest.mark.anyio
async def test_returns_prepared_response_and_records_the_call() -> None:
    response = _response()
    fake = FakeLlmClient(response)
    client: LlmClient = fake  # the fake satisfies the protocol (checked by mypy)

    result = await client.generate(system="sys", user="post", output_type=JobSummary)

    assert result is response
    assert fake.calls == [
        FakeLlmCall(system="sys", user="post", output_type=JobSummary)
    ]


@pytest.mark.anyio
async def test_raises_prepared_error_and_still_records_the_call() -> None:
    error = LlmBusyError("made-up busy error")
    fake = FakeLlmClient(error)

    with pytest.raises(LlmBusyError) as exc_info:
        await fake.generate(system="sys", user="post", output_type=JobSummary)

    assert exc_info.value is error
    assert len(fake.calls) == 1


@pytest.mark.anyio
async def test_wrong_output_type_is_a_test_setup_error() -> None:
    fake = FakeLlmClient(_response())

    with pytest.raises(TypeError, match="OtherModel"):
        await fake.generate(system="sys", user="post", output_type=OtherModel)
