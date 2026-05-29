"""Compute per-run cost using CONTEST pricing, not vendor real-world prices."""

from . import PRICING_PER_M_TOKENS


def cost_dollars(model: str, input_tokens: int, output_tokens: int) -> float:
    prices = PRICING_PER_M_TOKENS[model]
    return (input_tokens * prices["input"] + output_tokens * prices["output"]) / 1_000_000
