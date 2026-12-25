# 17. Onboarding Guide

**Plans the first week from your handbook and answers questions with the source.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

New colleagues ask the same questions and miss important rules.

Made for: cafes, shops and small teams with a handbook.

## Features

- Plan with real working days
- Shows what comes from the handbook and what is a suggestion
- Question mode that remembers the conversation you send

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a17_onboarding.py`](../../microagents/agents/a17_onboarding.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `handbook` | file | Yes | - |
| `mode` | one of: plan, question | No | - |
| `first_name` | string | No | - |
| `role` | string | Yes | - |
| `start_date` | date | No | - |
| `manager` | string | No | - |
| `experience` | one of: Junior, Mid-level, Senior | No | - |
| `question` | string | No | Needed in question mode |
| `conversation` | list | No | Earlier messages, oldest first |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `welcome_message`, `steps`, `rules`, `tools`, `manager_checklist`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 17                         # built-in example
python -m microagents run 17 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/17/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/17-onboarding-guide/example-input.json
```

In n8n, import `n8n/connected/Agent 17 - Onboarding Guide.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "17"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "17"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not know public holidays
- Only as good as the handbook

## Estimated cost

For a handbook of 25 pages: about **0.0039 USD** with `gpt-6-luna`, or 0.038 USD with `gpt-6.1-terra`.

This is a calculation with 16,000 input tokens, 4,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Set-up fee plus a small monthly plan. This is an idea, not proven demand.
