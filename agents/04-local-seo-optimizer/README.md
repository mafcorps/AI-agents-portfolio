# 04. Local SEO Optimizer

**Finds what is missing in a Google Business Profile and writes the improvements.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Local businesses lose customers because their Google profile is incomplete.

Made for: restaurants, salons, shops and trades.

## Features

- Separates what is missing from what nobody checked
- A profile description ready to paste
- 10 search terms, 4 posts and 3 reply templates
- Review themes only with a real quote

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a04_local_seo.py`](../../microagents/agents/a04_local_seo.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `business_name` | string | Yes | - |
| `business_type` | one of: Physical store, Service area, Online, Hybrid | No | - |
| `location` | string | No | - |
| `category` | string | Yes | - |
| `services` | string | Yes | - |
| `audience` | string | No | - |
| `competitors` | string | No | - |
| `website_url` | string | No | - |
| `profile_details` | string | No | Text copied from the Google Business Profile |
| `reviews` | list | No | One review per item, copied from the profile |
| `tone` | one of: Professional, Friendly, Premium, Casual | No | - |
| `goal` | string | No | - |
| `has` | list | No | Checked and present on the profile |
| `missing` | list | No | Checked and really absent. Anything in neither list is reported as not checked |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `profile_description`, `findings`, `keywords`, `review_themes`, `reply_templates`, `posts`, `ask_the_owner`, `first_7_days`, `first_30_days`, `first_90_days`, `kpis`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 04                         # built-in example
python -m microagents run 04 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/04/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/04-local-seo-optimizer/example-input.json
```

In n8n, import `n8n/connected/Agent 04 - Local SEO Optimizer.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "04"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "04"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not open the Google profile. You copy the data
- No search volumes and no ranking promise

## Estimated cost

For a profile with 10 reviews: about **0.0025 USD** with `gpt-6-luna`, or 0.025 USD with `gpt-6.1-terra`.

This is a calculation with 2,500 input tokens, 4,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

The working tool behind a paid profile clean-up service. This is an idea, not proven demand.
