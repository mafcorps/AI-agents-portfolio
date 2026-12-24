"""Estimated costs in USD. Prices were read on 2026-12-24 and can change: check before quoting a customer.

OpenAI: https://developers.openai.com/api/docs/pricing
Tavily: https://docs.tavily.com/documentation/api-credits (1 credit basic, 2 credits advanced)
"""
PER_MILLION = {  # model: (input, output)
    "gpt-6-luna": (0.10, 0.50),
    "gpt-6.1-terra": (1.00, 5.00),
    "gpt-4.1": (2.00, 8.00),  # leaves the API on 2027-01-14
}
TAVILY_CREDIT = 0.008


def estimate(model: str, input_tokens: int, output_tokens: int, search_credits: int = 0):
    """Return the estimate, or None when the model has no price here (never guess)."""
    if model not in PER_MILLION:
        return None if (input_tokens or output_tokens) else round(search_credits * TAVILY_CREDIT, 6)
    i, o = PER_MILLION[model]
    return round(input_tokens * i / 1e6 + output_tokens * o / 1e6 + search_credits * TAVILY_CREDIT, 6)
