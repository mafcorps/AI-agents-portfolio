# 20. Returns Assistant

**Applies the return policy and EU rules, and drafts the reply. It never refunds.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: postage labels and a shop connection.

## The problem

Return requests take time, and a wrong refusal can break consumer law.

Made for: small online shops.

## Features

- Fixed rules decide, the AI only writes
- Protects the 14-day right of withdrawal in the EU
- Faulty, wrong and dangerous items always go to a person
- Never promises a refund

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a20_returns.py`](../../microagents/agents/a20_returns.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `shop_name` | string | Yes | - |
| `order_number` | string | Yes | - |
| `customer_first_name` | string | No | - |
| `item` | string | Yes | - |
| `delivery_date` | date | Yes | - |
| `request_date` | date | Yes | - |
| `return_window_days` | integer | Yes | - |
| `item_condition` | one of: unused, opened, used, unknown | No | - |
| `reason` | one of: changed_mind, wrong_size, faulty, wrong_item, other | No | - |
| `final_sale` | boolean | No | - |
| `distance_sale_to_eu_consumer` | boolean | No | Bought online or by phone by a consumer in the EU |
| `withdrawal_exception` | one of: none, custom_made, sealed_hygiene_opened, perishable, digital_started | No | - |
| `return_address` | string | Yes | - |
| `who_pays_return` | one of: customer, shop, not_set | No | - |
| `customer_message` | string | No | - |
| `previous_requests` | list | No | Order and item keys already handled |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `reply`, `team_notes`, `contradictions`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 20                         # built-in example
python -m microagents run 20 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/20/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/20-returns-assistant/example-input.json
```

In n8n, import `n8n/connected/Agent 20 - Returns Assistant.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "20"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "20"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not create postage labels
- Only covers the main EU rules. National rules can give more rights

## Estimated cost

For one request: about **0.0008 USD** with `gpt-6-luna`, or 0.008 USD with `gpt-6.1-terra`.

This is a calculation with 1,800 input tokens, 1,200 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan for online shops. This is an idea, not proven demand.
