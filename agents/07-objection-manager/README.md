# 07. Objection Manager

**Gives three honest answers to a sales objection.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Salespeople improvise when a customer objects.

Made for: small sales teams.

## Features

- Three different strategies
- Confidence is limited by the proof in your own history
- No pressure and no invented numbers

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a07_objection.py`](../../microagents/agents/a07_objection.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `objection` | string | Yes | - |
| `customer_name` | string | No | - |
| `product_service` | string | Yes | - |
| `customer_profile` | string | No | - |
| `sales_stage` | one of: First contact, Discovery, Proposal sent, Negotiation, Closing | No | - |
| `previous_conversation` | string | No | - |
| `sales_history` | list | No | - |
| `tone` | one of: Professional, Friendly, Confident, Consultative | No | - |
| `additional_context` | string | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `likely_concern`, `concern_evidence`, `strategies`, `best`, `best_reason`, `follow_up_question`, `coach_tips`. Values calculated by fixed rules are added next to them.

## API requirements

For real use. The simulated mode needs no keys.

- `OPENAI_API_KEY`: always

## Installation and configuration

```bash
pip install -e ".[api]"
cp .env.example .env
```

Fill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).

## Run it

```bash
python -m microagents run 07                         # built-in example
python -m microagents run 07 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/07/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/07-objection-manager/example-input.json
```

In n8n, import `n8n/connected/Agent 07 - Objection Manager.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "07"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "07"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not learn by itself from new sales

## Estimated cost

For one objection with 10 past cases: about **0.0014 USD** with `gpt-6-luna`, or 0.015 USD with `gpt-6.1-terra`.

This is a calculation with 2,000 input tokens, 2,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Add-on for a sales package. This is an idea, not proven demand.
