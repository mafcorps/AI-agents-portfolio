# 14. CV Screener

**Shows the evidence in each CV for every job requirement. People decide.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: legal review and a bias test.

## The problem

Comparing many CVs fairly takes days.

Made for: small companies that hire now and then.

## Features

- One separate AI call per CV
- Personal details are removed first
- Each requirement needs a quote. Ties share a position
- Refuses requirements that may discriminate

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a14_cv_screener.py`](../../microagents/agents/a14_cv_screener.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `cvs` | list of files | Yes | - |
| `job_title` | string | Yes | - |
| `job_description` | string | Yes | - |
| `must_have` | list | Yes | - |
| `nice_to_have` | list | No | - |
| `shortlist_size` | integer | No | - |
| `candidates_informed` | boolean | No | Were the candidates told that AI helps to read the CVs? |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `findings`, `unclear_points`, `interview_questions`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 14                         # built-in example
python -m microagents run 14 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/14/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/14-cv-screener/example-input.json
```

In n8n, import `n8n/connected/Agent 14 - CV Screener.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "14"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "14"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result. A person must read every CV. This report never rejects anyone.

## Limits

- Recruitment is a high-risk use in the EU AI Act. The duties for these systems apply from 2 December 2027
- Needs a legal basis, information for candidates and deletion rules under the GDPR
- Names in the text are not removed
- Cannot read scans

## Estimated cost

For 20 CVs: about **0.0160 USD** with `gpt-6-luna`, or 0.160 USD with `gpt-6.1-terra`.

This is a calculation with 40,000 input tokens, 24,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Do not sell before a legal review. This is an idea, not proven demand.
