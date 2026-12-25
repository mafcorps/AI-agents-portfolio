# 11. Clip Finder

**Finds the best Shorts inside a long video, with exact times.**

Status: **development complete, tested with simulated AI. The real AI answered, but the example had no useful clip. New example, not tested again yet.** Not ready for customers. Next step after that: transcription test with real audio.

## The problem

Finding good Shorts in a long video takes hours.

Made for: podcasters, coaches and video editors.

## Features

- Reads SRT, VTT and lines with times
- Times come from the transcript, never from the AI
- Removes overlapping clips and wrong lengths

## Architecture

1. Checks the input. Wrong input is refused before any cost.
2. Fixed rules prepare the data and take every decision that can be a rule.
3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.
4. The answer is checked again: quotes, numbers, limits and forbidden promises.
5. You get a result, a report and the reasons for human review.

Code: [`microagents/agents/a11_clip_finder.py`](../../microagents/agents/a11_clip_finder.py)

## Input

| Field | Type | Required | Notes |
| --- | --- | --- | --- |
| `language` | one of: English, Portuguese, Spanish, French, German, Dutch | No | Language of the result |
| `video_title` | string | Yes | - |
| `brand` | string | No | - |
| `target_audience` | string | Yes | - |
| `transcript` | string | No | Plain text, or lines with times, SRT or VTT |
| `transcript_file` | file | No | - |
| `audio_file` | file | No | Transcribed first. The transcript has no times |
| `clips` | one of: 3, 5, 8 | No | - |
| `platforms` | list | No | - |
| `min_seconds` | integer | No | - |
| `max_seconds` | integer | No | - |

Files are sent as `{"filename": "a.pdf", "content_base64": "..."}`, up to 10 MB each.

## Output

Every agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).

The AI part of `result` has: `clips`. Values calculated by fixed rules are added next to them.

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
python -m microagents run 11                         # built-in example
python -m microagents run 11 my-input.json           # your own input
```

```bash
curl -X POST http://127.0.0.1:8020/v1/agents/11/run \
  -H "X-API-Key: $SERVICE_API_KEY" -H "Content-Type: application/json" \
  -d @agents/11-clip-finder/example-input.json
```

In n8n, import `n8n/connected/Agent 11 - Clip Finder.json`, or the version without the service from `n8n/standalone`.

## Tests

```bash
python -m pytest -k "11"                              # free, simulated AI
MICROAGENTS_MODE=real python -m pytest -m real_api -k "11"   # real AI, costs money
```

## Security and human review

- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.
- The log keeps numbers only, never the content.
- The input goes to OpenAI. Tell your customers, and sign the data agreements before you use personal data.
- A person must check every result.

## Limits

- Does not cut the video
- Audio is transcribed without times, because the current OpenAI model does not give them

## Estimated cost

For a video of one hour: about **0.0039 USD** with `gpt-6-luna`, or 0.039 USD with `gpt-6.1-terra`.

This is a calculation with 14,000 input tokens, 5,000 output tokens and 0 search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.

## Commercial use

Pay per video. This is an idea, not proven demand.
