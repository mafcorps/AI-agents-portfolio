# 06. ProposalCraft

**Turns a client briefing into a proposal without inventing prices or promises.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Proposals take hours and often promise too much.

Made for: freelancers and small service companies.

## Features

- Price, time and terms come only from you
- Marks each deliverable as confirmed or proposed
- Separate internal notes with risks

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a06_proposal.py`](../../microagents/agents/a06_proposal.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `client_name` | string | No | - |
| `client_briefing` | string | Yes | - |
| `company_name` | string | Yes | - |
| `company_description` | string | Yes | - |
| `product_service` | string | Yes | - |
| `price` | string | No | - |
| `currency` | one of: EUR, USD, GBP, AED, Other | No | - |
| `delivery_time` | string | No | - |
| `additional_requirements` | string | No | - |
| `terms` | string | No | - |
| `tone` | one of: Professional, Corporate, Persuasive, Consultative | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `executive_summary`, `client_needs`, `solution`, `scope`, `out_of_scope`, `deliverables`, `milestones`, `next_steps`, `internal`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 06                         # built-in example
python -m microagents run 06 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/06/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/06-proposalcraft/example-input.json
```

In n8n, import `n8n/connected/Agent 06 - ProposalCraft.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "06"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "06"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Exports text, not a signed PDF
- Not a contract

## Estimated cost

For a briefing of one page: about **0.0020 USD** with `gpt-6-luna`, or 0.020 USD with `gpt-6.1-terra`.

This is a calculation with 2,500 input tokens, 3,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Monthly plan for freelancers. This is an idea, not proven demand.
