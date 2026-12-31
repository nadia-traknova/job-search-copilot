import pytest

from app.llm.errors import LlmConfigError
from app.llm.pricing import price_for


def test_one_million_tokens_each_way_on_sonnet() -> None:
    price = price_for("claude-sonnet-5-5")

    assert price.cost_usd(1_000_000, 1_000_000) == pytest.approx(12.0)


def test_small_call_cost() -> None:
    price = price_for("claude-opus-5-5")

    # 2,500 in at $4/MTok + 800 out at $20/MTok
    assert price.cost_usd(2_500, 800) == pytest.approx(0.01 + 0.016)


def test_zero_tokens_cost_nothing() -> None:
    assert price_for("claude-sonnet-5-5").cost_usd(0, 0) == 0


@pytest.mark.parametrize("model", ["claude-haiku-5-5", "made-up-model"])
def test_unpriced_model_raises_config_error(model: str) -> None:
    with pytest.raises(LlmConfigError, match=model):
        price_for(model)
