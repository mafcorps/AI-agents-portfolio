# 13. Form Qualifier

**Scores each new enquiry with the same rules and drafts the reply.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: connection to a real website form.

## The problem

Teams answer new enquiries late and in the wrong order.

Made for: service companies with a contact form.

## Features

- The same answers always give the same score
- You set the weights
- Reads missing answers from the message only with proof

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a13_form_qualifier.py`](../../microagents/agents/a13_form_qualifier.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `contact_name` | string | No | - |
| `contact_email` | string | No | - |
| `company` | string | No | - |
| `message` | string | Yes | - |
| `what_you_sell` | string | Yes | - |
| `ideal_customer` | string | No | - |
| `budget` | one of: above_minimum, around_minimum, below_minimum, unknown | No | - |
| `timeline` | one of: within_1_month, 1_to_3_months, later, unknown | No | - |
| `role` | one of: decision_maker, influencer, researcher, unknown | No | - |
| `fit` | one of: strong, partial, weak, unknown | No | - |
| `weights` | object | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `need`, `readings`, `contradictions`, `questions`, `first_reply`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 13                         # built-in example
python -m microagents run 13 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/13/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/13-form-qualifier/example-input.json
```

In n8n, import `n8n/connected/Agent 13 - Form Qualifier.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "13"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "13"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Your website must send the form to the API
- It does not check if the company exists

## Estimated cost

For one enquiry: about **0.0009 USD** with `gpt-6-luna`, or 0.009 USD with `gpt-6.1-terra`.

This is a calculation with 2,000 input tokens, 1,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan, installed on the customer's website. This is an idea, not proven demand.
