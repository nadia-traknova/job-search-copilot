"""Model prices, used to log and store the cost of each LLM call."""

from dataclasses import dataclass

from app.llm.errors import LlmConfigError

_TOKENS_PER_MTOK = 1_000_000


@dataclass(frozen=True, kw_only=True)
class ModelPrice:
    """Standard prices in USD per million tokens (no batch or cache discounts)."""

    input_usd_per_mtok: float
    output_usd_per_mtok: float

    def cost_usd(self, input_tokens: int, output_tokens: int) -> float:
        """Cost of one call.

        `output_tokens` already includes thinking tokens (the API bills thinking as
        output), so thinking is never added separately.
        """
        return (
            input_tokens * self.input_usd_per_mtok
            + output_tokens * self.output_usd_per_mtok
        ) / _TOKENS_PER_MTOK


# From https://platform.claude.com/docs/en/about-claude/pricing (checked 29 Dec 2026).
# Claude Haiku 5.5 is left out on purpose: its price rises for prompts over 100K
# tokens, so one flat entry would be wrong for long prompts.
PRICES: dict[str, ModelPrice] = {
    "claude-sonnet-5-5": ModelPrice(input_usd_per_mtok=2.0, output_usd_per_mtok=10.0),
    "claude-opus-5-5": ModelPrice(input_usd_per_mtok=4.0, output_usd_per_mtok=20.0),
}


def price_for(model: str) -> ModelPrice:
    """The price of `model`; raises LlmConfigError if it isn't in the table."""
    try:
        return PRICES[model]
    except KeyError:
        raise LlmConfigError(
            f"No price for model {model!r}: add it to app/llm/pricing.py"
        ) from None
