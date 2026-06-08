"""
Credit / token-unit estimation for GitHub Models.

GitHub Models bills all usage in a unified "token unit": a token unit is
input_tokens * input_multiplier + output_tokens * output_multiplier, and your
bill is token_units * unit_price. GitHub Copilot's usage-based billing uses
"GitHub AI Credits" priced per model.

The numbers below are PLACEHOLDERS so the dashboard runs out of the box. Replace
them with the real multipliers for the models you use, from GitHub's
"Costs and multipliers for using GitHub Models" documentation:
https://docs.github.com/billing/managing-billing-for-your-products/about-billing-for-github-models

The GitHub billing API (see billing.py) is the source of truth for what you are
actually charged. These multipliers only power the live, per-session estimate
shown between billing syncs.
"""

# Price of one token unit, in "credits". Keep at 1.0 to report token units directly.
UNIT_PRICE = 1.0

# Per-model multipliers. Keys should match the model id you send to the API
# (e.g. "openai/gpt-4o"). "default" is used for any model not listed.
MODEL_MULTIPLIERS = {
    "openai/gpt-4o":        {"input": 1.0,  "output": 4.0},
    "openai/gpt-4o-mini":   {"input": 0.15, "output": 0.6},
    "openai/o3-mini":       {"input": 1.1,  "output": 4.4},
    "anthropic/claude-3.5-sonnet": {"input": 3.0, "output": 15.0},
    "meta/llama-3.1-70b":   {"input": 0.6,  "output": 0.6},
    "default":              {"input": 1.0,  "output": 3.0},
}


def estimate_credits(model: str, input_tokens: int, output_tokens: int) -> float:
    """Estimate the credits (token units * unit price) for one request."""
    m = MODEL_MULTIPLIERS.get(model, MODEL_MULTIPLIERS["default"])
    token_units = (input_tokens or 0) * m["input"] + (output_tokens or 0) * m["output"]
    return round(token_units * UNIT_PRICE, 4)
