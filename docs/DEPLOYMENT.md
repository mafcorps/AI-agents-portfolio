# Installation and deployment

## 1. On your computer, free

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m pytest
python -m microagents run 01
```

## 2. With the real AI

1. Create an OpenAI key at [platform.openai.com](https://platform.openai.com) and set a low monthly limit.
2. Create a Tavily key at [app.tavily.com](https://app.tavily.com). Agents 05 and 12 need it.
3. Run `cp .env.example .env` and fill in the keys. Set `MICROAGENTS_MODE=real`.
4. Test one agent: `python -m microagents run 09`
5. Test all of them. This costs money:

```bash
set -a; source .env; set +a
python -m pytest -m real_api
```

Read the results yourself. A test can check the structure, but not if the advice is good.

Never paste a key in a chat, a workflow or a commit.

## 3. With forms in n8n

You need [Docker Desktop](https://www.docker.com/products/docker-desktop/). n8n and the agents then run on your own computer.

1. Create a service password and put it in `.env` as `SERVICE_API_KEY`. n8n needs it, also in mock mode:
   `python -c "import secrets; print(secrets.token_urlsafe(32))"`
2. Start both: `docker compose up -d --build`
3. Open <http://localhost:5678> and create the local owner account.
4. Import a file from `n8n/connected`.
5. Open the node **Agents Service** and create a **Header Auth** credential. The name is `X-API-Key` and the value is your service password.
6. Open the form with **Execute workflow**, or activate the workflow.

The Docker files were written but not started, because the development computer had no Docker.

For a workflow from `n8n/standalone`, add an **OpenAI** credential. For 01, 02, 05 and 12 add a **Header Auth** credential too: the name is `Authorization` and the value is `Bearer` followed by a space and your Tavily key.

## 4. On a server

Do this only after the list in [READINESS.md](READINESS.md) is done.

1. Use a server in the EU if you handle EU customer data.
2. Set `MICROAGENTS_MODE=production` and a service password of at least 24 characters. The service refuses to start without it.
3. Put HTTPS in front of it, for example with Caddy. Do not open port 8020 or 5678 to the internet.
4. Watch `/health` and `runs/runs.jsonl`.

**Update:** keep the old image, build the new one, test `/health`, then switch.
**Go back:** start the old image again. The service has no database.

## Common problems

| Message | Solution |
| --- | --- |
| `MISSING_CREDENTIAL` | A key is missing in `.env` |
| `AUTH` | The key is wrong or was revoked |
| `QUOTA` | Add credit at OpenAI or Tavily |
| `RATE_LIMIT` | Wait and try again |
| `NO_TEXT_IN_PDF` | The PDF is a scan. Export it as text |
| 401 from the service | The `X-API-Key` is wrong |
| 403 from the service | `SERVICE_API_KEY` is empty |
