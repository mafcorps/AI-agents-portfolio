# 08. Technical Translator

**Translates technical documents and checks numbers and glossary.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers.

## The problem

Technical translations lose numbers, warnings or agreed terms.

Made for: manufacturers, importers and technical writers.

## Features

- Splits long documents without losing text
- Compares every number with the original
- Checks your glossary

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a08_translator.py`](../../microagents/agents/a08_translator.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `file` | file | No | - |
| `text` | string | No | - |
| `source_language` | choice | No | - |
| `target_language` | one of: English, Portuguese, Spanish, French, German, Italian, Dutch, Chinese, Japanese | Yes | - |
| `industry` | string | No | - |
| `specialisation` | string | No | - |
| `glossary` | list | No | - |
| `style` | one of: Technical and precise, Formal, Simplified, Instructional | No | - |
| `additional_instructions` | string | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `translation`, `terms`, `ambiguities`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 08                         # built-in example
python -m microagents run 08 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/08/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/08-technical-translator/example-input.json
```

In n8n, import `n8n/connected/Agent 08 - Technical Translator.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "08"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "08"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result. Technical translations need a specialist for safety, medical or legal use.

## Limits

- Not a certified translation
- Text only: the layout of the PDF is lost
- Numbers written as words are not compared

## Estimated cost

For a document of 10 pages: about **0.0092 USD** with `gpt-6-luna`, or 0.092 USD with `gpt-6.1-terra`.

This is a calculation with 12,000 input tokens, 16,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Pay per page, with human review. This is an idea, not proven demand.
