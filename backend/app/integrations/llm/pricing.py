"""
LLM cost estimation.

Prices are in USD per 1,000,000 tokens (May 2025 public pricing).
Returns None for unknown models rather than raising — cost is best-effort.
"""
from __future__ import annotations

# USD per 1M input tokens
_INPUT_PRICE: dict[str, float] = {
    # OpenAI
    "gpt-4o":               2.50,
    "gpt-4o-mini":          0.15,
    "gpt-4.1":              2.00,
    "gpt-4.1-mini":         0.40,
    # Anthropic (use versioned api_id as key)
    "claude-opus-4-7":      15.00,
    "claude-sonnet-4-6":     3.00,
    "claude-haiku-4-5-20251001": 0.80,
    # Gemini
    "gemini-2.5-flash":      0.15,
    "gemini-2.0-flash":      0.10,
    "gemini-1.5-flash":      0.075,
    # OpenRouter models (vary; these are representative)
    "anthropic/claude-3.5-sonnet":              3.00,
    "google/gemini-2.0-flash-exp:free":         0.00,
    "meta-llama/llama-3.3-70b-instruct":        0.07,
    "deepseek/deepseek-r1":                     0.55,
    "mistralai/mistral-small-3.1-24b-instruct": 0.10,
}

# USD per 1M output tokens
_OUTPUT_PRICE: dict[str, float] = {
    "gpt-4o":               10.00,
    "gpt-4o-mini":           0.60,
    "gpt-4.1":               8.00,
    "gpt-4.1-mini":          1.60,
    "claude-opus-4-7":      75.00,
    "claude-sonnet-4-6":    15.00,
    "claude-haiku-4-5-20251001": 4.00,
    "gemini-2.5-flash":      0.60,
    "gemini-2.0-flash":      0.40,
    "gemini-1.5-flash":      0.30,
    "anthropic/claude-3.5-sonnet":              15.00,
    "google/gemini-2.0-flash-exp:free":          0.00,
    "meta-llama/llama-3.3-70b-instruct":         0.07,
    "deepseek/deepseek-r1":                      2.19,
    "mistralai/mistral-small-3.1-24b-instruct":  0.30,
}


def estimate_cost(
    api_model_id: str,
    input_tokens: int,
    output_tokens: int,
) -> float | None:
    """
    Return estimated USD cost for a completion, or None if the model isn't priced.
    Result is rounded to 8 decimal places to avoid floating-point noise.
    """
    ip = _INPUT_PRICE.get(api_model_id)
    op = _OUTPUT_PRICE.get(api_model_id)
    if ip is None or op is None:
        return None
    return round(
        (input_tokens * ip + output_tokens * op) / 1_000_000,
        8,
    )
