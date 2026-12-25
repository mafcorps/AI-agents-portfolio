# 10. Crisis Feedback Manager

**Drafts the reply to a bad review and the note for the manager.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: automatic watching of review sites.

## The problem

One bad answer to a bad review costs customers.

Made for: restaurants, hotels, clinics and shops.

## Features

- Minimum severity from fixed rules
- Blocks promises that nobody authorised
- Finds repeated complaints with proof

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a10_crisis_feedback.py`](../../microagents/agents/a10_crisis_feedback.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `business_name` | string | Yes | - |
| `business_type` | string | Yes | - |
| `platform` | one of: Google, Trustpilot, TripAdvisor, Facebook, Yelp, Other | No | - |
| `customer_name` | string | No | - |
| `rating` | integer | Yes | - |
| `review` | string | Yes | - |
| `review_date` | date | No | - |
| `manager_email` | string | No | - |
| `contact_channel` | string | No | Public contact to invite the customer to, for example an email or phone |
| `previous_complaints` | list | No | - |
| `additional_context` | string | No | - |
| `authorised_offer` | string | No | Compensation the manager already approved |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `category`, `issues`, `customer_feeling`, `severity`, `severity_reason`, `public_reply`, `email_subject`, `email_body`, `actions_now`, `actions_later`, `patterns`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 10                         # built-in example
python -m microagents run 10 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/10/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/10-crisis-feedback-manager/example-input.json
```

In n8n, import `n8n/connected/Agent 10 - Crisis Feedback Manager.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "10"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "10"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- You paste the review. It does not watch Google or Trustpilot yet
- Does not publish replies

## Estimated cost

For one review: about **0.0012 USD** with `gpt-6-luna`, or 0.012 USD with `gpt-6.1-terra`.

This is a calculation with 2,000 input tokens, 2,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan together with the Google profile service. This is an idea, not proven demand.
