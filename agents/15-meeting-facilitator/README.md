# 15. Meeting Facilitator

**Writes the minutes and the task list, with proof for every decision.**

Status: **development complete, tested with simulated AI. Tried with the real AI on one easy and one hard example.** Not ready for customers. Next step after that: real audio, Trello and Notion tests.

## The problem

Decisions get lost after a meeting.

Made for: teams and associations.

## Features

- Decisions and tasks need a quote
- Fixed rules turn "by Friday" into a date, and never guess "next Friday"
- Prepares tasks for Trello or Notion and sends them only with approval

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a15_meeting_facilitator.py`](../../microagents/agents/a15_meeting_facilitator.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `title` | string | Yes | - |
| `meeting_date` | date | Yes | - |
| `participants` | list | Yes | - |
| `transcript` | string | No | - |
| `transcript_file` | file | No | - |
| `audio_file` | file | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `summary`, `decisions`, `tasks`, `proposals_not_decided`, `open_questions`, `next_meeting_words`. Values calculated by fixed rules are added next to them.

## API requirements

For real use. The simulated mode needs no keys.

- `OPENAI_API_KEY`: always
- `TRELLO_KEY` and `TRELLO_TOKEN`, or `NOTION_TOKEN`: optional, to send tasks

## Installation and configuration

```bash
pip install -e ".[api]"
cp .env.example .env
```

Fill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).

## Run it

```bash
python -m microagents run 15                         # built-in example
python -m microagents run 15 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/15/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/15-meeting-facilitator/example-input.json
```

In n8n, import `n8n/connected/Agent 15 - Meeting Facilitator.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "15"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "15"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Audio has no speaker names
- Ask everyone before you record

## Estimated cost

For a meeting of one hour: about **0.0029 USD** with `gpt-6-luna`, or 0.029 USD with `gpt-6.1-terra`.

This is a calculation with 12,000 input tokens, 3,500 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Add-on for a team package. This is an idea, not proven demand.
