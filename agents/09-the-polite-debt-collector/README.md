# 09. The Polite Debt Collector

**Finds overdue invoices and drafts a fitting reminder for each.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: direct connection to accounting software.

## The problem

Small companies are paid late because reminding customers is unpleasant and easy to forget.

Made for: freelancers and small companies that send invoices.

## Features

- Fixed rules decide who gets a reminder
- Finds duplicates, disputes, bad dates and unclear amounts
- Checks amount, number and tone of every email

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a09_debt_collector.py`](../../microagents/agents/a09_debt_collector.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `invoices` | file | Yes | CSV with invoice_number, customer_name, customer_email, due_date, amount, payment_status |
| `company_name` | string | Yes | - |
| `company_email` | string | Yes | - |
| `currency` | one of: EUR, USD, GBP, AED | No | - |
| `payment_instructions` | string | No | Added to each email exactly as written |
| `additional_instructions` | string | No | - |
| `max_emails` | integer | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `emails`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 09                         # built-in example
python -m microagents run 09 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/09/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/09-the-polite-debt-collector/example-input.json
```

In n8n, import `n8n/connected/Agent 09 - The Polite Debt Collector.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "09"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "09"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result. Check your bank account before sending: a payment may have arrived after this list was made.

## Limits

- Reads a CSV. It is not connected to accounting software
- Only for your own invoices. Collecting for others can need a licence
- Does not send emails

## Estimated cost

For 15 reminders: about **0.0026 USD** with `gpt-6-luna`, or 0.025 USD with `gpt-6.1-terra`.

This is a calculation with 3,000 input tokens, 4,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan, based on the number of invoices. This is an idea, not proven demand.
