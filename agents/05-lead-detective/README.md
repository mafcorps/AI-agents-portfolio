# 05. Lead Detective

**Researches a company with sources and writes the first contact.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Preparing a personal first contact takes too long.

Made for: freelancers and B2B sales teams.

## Features

- Two searches with sources
- Facts without a real quote are removed
- Separates proof from hypothesis

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a05_lead_detective.py`](../../microagents/agents/a05_lead_detective.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `contact_name` | string | No | - |
| `contact_role` | string | No | - |
| `company_name` | string | Yes | - |
| `company_website` | string | No | - |
| `location` | string | No | - |
| `product_service` | string | Yes | - |
| `ideal_customer` | string | No | - |
| `value_proposition` | string | Yes | - |
| `tone` | one of: Professional, Friendly, Direct, Consultative | No | - |
| `call_to_action` | string | Yes | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `same_company`, `summary`, `facts`, `pain_points`, `connection_request`, `first_message`, `follow_up`, `verify_first`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 05                         # built-in example
python -m microagents run 05 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/05/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/05-lead-detective/example-input.json
```

In n8n, import `n8n/connected/Agent 05 - Lead Detective.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "05"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "05"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI and the search terms go to Tavily. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not open LinkedIn and does not send messages
- Companies with common names need a person to check

## Estimated cost

For one company, two advanced searches: about **0.0345 USD** with `gpt-6-luna`, or 0.058 USD with `gpt-6.1-terra`.

This is a calculation with 8,000 input tokens, 3,500 output tokens and 4 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Pay per lead report. This is an idea, not proven demand.
