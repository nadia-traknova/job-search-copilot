"""Smoke test: one plain and one structured call to the Claude API."""

from typing import Literal

from anthropic import Anthropic
from anthropic.types import Usage
from pydantic import BaseModel

# Prices in USD per million tokens, from
# https://platform.claude.com/docs/en/about-claude/pricing (checked 22 Dec 2026).
MODEL = "claude-sonnet-5-5"
INPUT_USD_PER_MTOK = 2.0
OUTPUT_USD_PER_MTOK = 10.0
FICTIONAL_POST = """Starlord Labs (made up) is hiring a Senior Full-Stack Developer.
Hybrid: two days a week in our Tel Aviv office.
Must have: 5+ years of web development, React with TypeScript, Python.
Nice to have: experience calling LLM APIs, FastAPI, PostgreSQL.
You'll build AI features that summarize customer feedback.
"""


class PostSummary(BaseModel):
    role_title: str
    work_model: Literal["on-site", "hybrid", "remote", "unknown"]
    must_haves: list[str]


def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float:
    input_cost = input_tokens * INPUT_USD_PER_MTOK / 1_000_000
    output_cost = output_tokens * OUTPUT_USD_PER_MTOK / 1_000_000
    return input_cost + output_cost


def print_usage(usage: Usage) -> None:
    print(f"input tokens: {usage.input_tokens}")
    print(f"output tokens: {usage.output_tokens}")
    details = usage.output_tokens_details
    if details is not None:
        print(f"  -> of which thinking: {details.thinking_tokens}")
    cost = estimate_cost_usd(usage.input_tokens, usage.output_tokens)
    print(f"estimated cost: {cost:.5f}$")


def plain_call(client: Anthropic) -> None:
    print("=== plain call ===")
    message = client.messages.create(
        model=MODEL,
        max_tokens=2000,
        messages=[
            {"role": "user", "content": "In two sentences: what is a smoke test?"},
        ],
    )
    for block in message.content:
        if block.type == "text":
            print(block.text)

    print(f"stop reason: {message.stop_reason}")
    print_usage(message.usage)


def structured_call(client: Anthropic) -> None:
    print("=== structured call ===")
    response = client.messages.parse(
        model=MODEL,
        max_tokens=4000,
        system=(
            "You extract facts from job posts. Use only what the post says. "
            "If the work model isn't stated, use 'unknown'."
        ),
        messages=[
            {"role": "user", "content": f"Job post:\n\n{FICTIONAL_POST}"},
        ],
        output_format=PostSummary,
    )
    print(f"stop_reason: {response.stop_reason}")
    summary = response.parsed_output
    if summary is None:
        print("No structured output came back.")
    else:
        print(f"role: {summary.role_title}")
        print(f"work model: {summary.work_model}")
        print(f"must-haves: {', '.join(summary.must_haves)}")

    print_usage(response.usage)


def main() -> None:
    client = Anthropic()
    plain_call(client)
    structured_call(client)


if __name__ == "__main__":
    main()
