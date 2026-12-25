# 18. Expense Analyst

**Checks expenses and receipts against the policy with exact calculations.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: photo reading test with real receipts.

## The problem

Mistakes in expenses are found late, or never.

Made for: small companies without an expense tool.

## Features

- Exact calculations, never by the AI
- Limits, receipts, duplicates, dates and currencies
- Categories by rules first, AI second
- Reads photos of receipts

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a18_expense_analyst.py`](../../microagents/agents/a18_expense_analyst.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `expenses` | file | No | CSV with date, employee, vendor and amount. Category, currency and receipt are optional |
| `receipts` | list of files | No | Photos of receipts: jpg, png or webp |
| `company_name` | string | Yes | - |
| `currency` | one of: EUR, USD, GBP | No | - |
| `limits` | list | No | - |
| `receipt_required_from` | number | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `main_point`, `questions`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 18                         # built-in example
python -m microagents run 18 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/18/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/18-expense-analyst/example-input.json
```

In n8n, import `n8n/connected/Agent 18 - Expense Analyst.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "18"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "18"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Photos were tested only with a simulated AI
- Limits are per expense, not per day
- Not tax advice

## Estimated cost

For 100 expenses, 15 with a question: about **0.0026 USD** with `gpt-6-luna`, or 0.026 USD with `gpt-6.1-terra`.

This is a calculation with 6,000 input tokens, 4,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan, based on the number of employees. This is an idea, not proven demand.
