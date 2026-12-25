# 02. Content Pulse

**Plans up to 30 days of short videos with scripts and captions.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Owners know they should post, but do not know what.

Made for: local businesses and creators.

## Features

- 7, 14 or 30 complete days with scripts
- Every trend needs a link
- Never skips a day: it asks again or fails

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a02_content_pulse.py`](../../microagents/agents/a02_content_pulse.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `business_name` | string | Yes | - |
| `industry` | string | Yes | - |
| `business_description` | string | Yes | - |
| `products_services` | string | Yes | - |
| `target_audience` | string | Yes | - |
| `platforms` | one of: TikTok, Instagram, Both | No | - |
| `tone` | one of: Professional, Casual, Educational, Humorous, Luxury, Inspirational | No | - |
| `objective` | one of: Brand Awareness, Engagement, Lead Generation, Sales, Community Growth | No | - |
| `days` | one of: 7, 14, 30 | No | - |
| `additional_info` | string | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `summary`, `pillars`, `trends`, `ask_the_owner`, `kpis`, `opportunities`, `days`. Values calculated by fixed rules are added next to them.

## API requirements

For real use. The simulated mode needs no keys.

- `OPENAI_API_KEY`: always
- `TAVILY_API_KEY`: optional, for market context

## Installation and configuration

```bash
pip install -e ".[api]"
cp .env.example .env
```

Fill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).

## Run it

```bash
python -m microagents run 02                         # built-in example
python -m microagents run 02 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/02/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/02-content-pulse/example-input.json
```

In n8n, import `n8n/connected/Agent 02 - Content Pulse.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "02"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "02"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI and the search terms go to Tavily. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not publish or schedule
- Trends are only as good as the search

## Estimated cost

For 30 days in four calls: about **0.0286 USD** with `gpt-6-luna`, or 0.142 USD with `gpt-6.1-terra`.

This is a calculation with 16,000 input tokens, 22,000 output tokens and 2 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

A monthly content plan. This is an idea, not proven demand.
