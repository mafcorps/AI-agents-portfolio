# 16. Contract Auditor

**Shows risky clauses, deadlines and penalties with the page and exact words.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

People sign contracts without seeing the renewal or the penalty.

Made for: freelancers, tenants and small companies.

## Features

- Every risk has the exact words and the page
- Invented clauses are removed
- Reads long contracts in parts, without skipping pages

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a16_contract_auditor.py`](../../microagents/agents/a16_contract_auditor.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `contract` | file | No | - |
| `contract_text` | string | No | - |
| `my_side` | one of: Customer, Supplier, Employee, Tenant, Landlord, Other | No | - |
| `contract_type` | string | No | - |
| `concerns` | string | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `parties`, `summary`, `duration`, `total_cost`, `risks`, `deadlines`, `questions`, `for_the_lawyer`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 16                         # built-in example
python -m microagents run 16 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/16/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/16-contract-auditor/example-input.json
```

In n8n, import `n8n/connected/Agent 16 - Contract Auditor.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "16"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "16"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result. This is a reading aid, not legal advice. A lawyer should check important contracts.

## Limits

- Not legal advice
- Cannot read scans
- "Topics not mentioned" looks for usual words in English, Portuguese and Dutch

## Estimated cost

For a contract of 20 pages: about **0.0043 USD** with `gpt-6-luna`, or 0.043 USD with `gpt-6.1-terra`.

This is a calculation with 18,000 input tokens, 5,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Pay per contract, with a clear warning. This is an idea, not proven demand.
