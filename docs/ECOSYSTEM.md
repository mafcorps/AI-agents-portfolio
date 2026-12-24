# The ecosystem

This page explains how the 20 agents work together and how to add them to a central system.

## One run, step by step

```text
form, API or command line
        |
   check the input        wrong input stops here, before any cost
        |
   fixed rules            dates, money, scores, limits, decisions
        |
   AI                     answers in a fixed structure
        |
   check the answer       quotes, numbers, forbidden promises
        |
   result, report, reasons for review
```

**Rules decide and the AI writes.** Money, dates, scores and decisions about returns or reminders are normal code. The AI reads, writes and suggests. Agents 01, 02, 03 and 08 depend more on the AI, because writing is their whole job.

## Shared parts

| File in `microagents/core` | Job |
| --- | --- |
| `contract.py` | The steps above and the shape of every answer |
| `config.py` | Settings from environment variables |
| `llm.py` | OpenAI and the simulated AI, retries, structured answers, transcription |
| `search.py` | Tavily, the page reader, and protection against private addresses |
| `files.py` | PDF, CSV and text, with size limits |
| `text.py` | Quotes, amounts, and detection of orders hidden in text |
| `retrieval.py` | Search in documents, used by 17 and 19 |
| `costs.py` | Prices and cost per run |
| `runlog.py` | One line per run, without content |

## Three modes

| Mode | AI and search | Use |
| --- | --- | --- |
| `mock` | Simulated and free. Every report says so | Development and demos |
| `real` | Real keys, real costs | Your own tests |
| `production` | Real keys, and a service password is required | Customers, after the readiness list is done |

The name of the mode is in every answer. `production` is a setting. It does not mean that an agent was approved for production.

## Connect a central command

A central system needs only these addresses:

| Address | Gives |
| --- | --- |
| `GET /health` | Whether the service is on |
| `GET /v1/status` | Mode, model and which services are configured. Never the keys |
| `GET /v1/agents` | The list of agents |
| `GET /v1/agents/{id}/schema` | Input fields, output shape and an example |
| `POST /v1/agents/{id}/run` | Runs one agent |

Send the header `X-API-Key`. Send `Idempotency-Key` too, so a repeated request within ten minutes is not paid twice.

Read `status` and `human_review` first. Never send anything to a customer when `human_review.required` is true and nobody has looked.

Each agent can also run alone: `python -m microagents run 09 input.json`, or `get_agent("09").run({...})` in Python.

## Useful combinations

These are ideas. No automatic chain exists yet, and a person should approve between the steps.

- **Sales:** 12 finds signals, 05 studies the company, 06 writes the proposal, 07 prepares for objections.
- **Local business:** 04 improves the profile, 10 answers reviews, 02 plans posts.
- **Online shop:** 19 answers questions, 20 handles returns.
- **Office:** 09 follows invoices, 18 checks expenses, 15 turns meetings into tasks.

## Monitoring

Every run adds one line to `runs/runs.jsonl`: time, agent, mode, status, duration, AI calls, tokens, search credits, estimated cost and error code. Names, texts and files are never written there.

## Which n8n version should I use?

| | Connected | Standalone |
| --- | --- | --- |
| Needs | n8n and the Python service | Only n8n |
| Checks after the AI | All | None or few |
| Costs and logs | Yes | No |
| Extra functions, such as audio, receipts and page numbers | Yes. A few advanced settings only through the API | No |

Use **connected** for anything a customer will see. The standalone version is for quick use and learning.

## Change something

- **Another model:** set `MICROAGENTS_MODEL` and add its price in `costs.py`.
- **Another agent:** copy one file in `microagents/agents`, add it to `registry.py`, add its text to `scripts/build_docs.py`, and run the tests.
- **The guides:** run `python scripts/build_docs.py`. Do not edit `agents/*/README.md` by hand.
