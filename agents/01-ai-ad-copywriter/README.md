# 01. AI Ad Copywriter

**Writes Meta and Google ads that respect the facts and the platform limits.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Small businesses write ads that break the limits of the platform or promise things they do not offer.

Made for: local shops, freelancers and small agencies.

## Features

- 5 ads for each platform you choose
- Counts the characters of every Google headline and description
- Flags numbers that you did not supply

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a01_ad_copywriter.py`](../../microagents/agents/a01_ad_copywriter.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `business_name` | string | Yes | - |
| `website_url` | string | No | - |
| `product_service` | string | Yes | - |
| `target_audience` | string | Yes | - |
| `objective` | string | Yes | - |
| `platform` | one of: Meta Ads, Google Ads, Both | No | - |
| `additional_info` | string | No | - |
| `use_research` | boolean | No | Search the web for context |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `meta_ads`, `google_ads`, `recommendations`. Values calculated by fixed rules are added next to them.

## API requirements

For real use. The simulated mode needs no keys.

- `OPENAI_API_KEY`: always
- `TAVILY_API_KEY`: optional, for market context

## Installation and configuration

```bash
pip install -e ".[api]"
cp .env.example .env
```

Fill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).

## Run it

```bash
python -m microagents run 01                         # built-in example
python -m microagents run 01 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/01/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/01-ai-ad-copywriter/example-input.json
```

In n8n, import `n8n/connected/Agent 01 - AI Ad Copywriter.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "01"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "01"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI and the search terms go to Tavily. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not publish ads or manage budgets
- Does not predict results

## Estimated cost

For 10 ads with one basic search: about **0.0105 USD** with `gpt-6-luna`, or 0.033 USD with `gpt-6.1-terra`.

This is a calculation with 2,500 input tokens, 4,500 output tokens and 1 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

A one-off ad pack, or part of a monthly service. This is an idea, not proven demand.
