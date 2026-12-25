# 12. Buying Signal Hunter

**Finds public signs that a company needs what you sell, with proof.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: a schedule and an alert.

## The problem

Sales teams mistake growth news for buying intent.

Made for: B2B companies with a clear niche.

## Features

- Three searches with sources
- Points come from fixed rules: growth alone never scores high
- Scheduled runs can show only new signals

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a12_buying_signals.py`](../../microagents/agents/a12_buying_signals.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `target` | string | Yes | A company, or a type of company |
| `location` | string | No | - |
| `product_service` | string | Yes | - |
| `problem_solved` | string | Yes | The problem your product solves, in the words of a customer |
| `period` | one of: week, month, year | No | - |
| `known_signal_ids` | list | No | Signals already seen, so that a scheduled run shows only new ones |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `signals`, `first_message`, `ambiguities`. Values calculated by fixed rules are added next to them.

## API requirements

For real use. The simulated mode needs no keys.

- `OPENAI_API_KEY`: always
- `TAVILY_API_KEY`: always

## Installation and configuration

```bash
pip install -e ".[api]"
cp .env.example .env
```

Fill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).

## Run it

```bash
python -m microagents run 12                         # built-in example
python -m microagents run 12 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/12/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/12-buying-signal-hunter/example-input.json
```

In n8n, import `n8n/connected/Agent 12 - Buying Signal Hunter.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "12"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "12"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI and the search terms go to Tavily. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Sees only public pages that Tavily finds
- Does not watch social networks
- Dates are missing on some pages

## Estimated cost

For one market, three advanced searches: about **0.0513 USD** with `gpt-6-luna`, or 0.081 USD with `gpt-6.1-terra`.

This is a calculation with 13,000 input tokens, 4,000 output tokens and 6 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Weekly report by subscription. This is an idea, not proven demand.
