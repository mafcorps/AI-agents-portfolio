# AI Micro Agents

20 small AI agents for small businesses. Each one does one job, checks its own work and tells you when a person must look.

**Status:** the code is complete and tested with simulated AI. All 20 were also tried with the real AI, on one easy and one hard example each. No agent works without a person: read every result before a customer sees it. See [docs/READINESS.md](docs/READINESS.md).

## The agents

| # | Agent | What it does |
| --- | --- | --- |
| 01 | [AI Ad Copywriter](agents/01-ai-ad-copywriter/README.md) | Writes Meta and Google ads that respect the facts and the platform limits |
| 02 | [Content Pulse](agents/02-content-pulse/README.md) | Plans up to 30 days of short videos with scripts and captions |
| 03 | [ContentForge](agents/03-contentforge/README.md) | Turns one article into an X thread, a LinkedIn carousel and a sales email |
| 04 | [Local SEO Optimizer](agents/04-local-seo-optimizer/README.md) | Finds what is missing in a Google Business Profile and writes the improvements |
| 05 | [Lead Detective](agents/05-lead-detective/README.md) | Researches a company with sources and writes the first contact |
| 06 | [ProposalCraft](agents/06-proposalcraft/README.md) | Turns a client briefing into a proposal without inventing prices or promises |
| 07 | [Objection Manager](agents/07-objection-manager/README.md) | Gives three honest answers to a sales objection |
| 08 | [Technical Translator](agents/08-technical-translator/README.md) | Translates technical documents and checks numbers and glossary |
| 09 | [The Polite Debt Collector](agents/09-the-polite-debt-collector/README.md) | Finds overdue invoices and drafts a fitting reminder for each |
| 10 | [Crisis Feedback Manager](agents/10-crisis-feedback-manager/README.md) | Drafts the reply to a bad review and the note for the manager |
| 11 | [Clip Finder](agents/11-clip-finder/README.md) | Finds the best Shorts inside a long video, with exact times |
| 12 | [Buying Signal Hunter](agents/12-buying-signal-hunter/README.md) | Finds public signs that a company needs what you sell, with proof |
| 13 | [Form Qualifier](agents/13-form-qualifier/README.md) | Scores each new enquiry with the same rules and drafts the reply |
| 14 | [CV Screener](agents/14-cv-screener/README.md) | Shows the evidence in each CV for every job requirement. People decide |
| 15 | [Meeting Facilitator](agents/15-meeting-facilitator/README.md) | Writes the minutes and the task list, with proof for every decision |
| 16 | [Contract Auditor](agents/16-contract-auditor/README.md) | Shows risky clauses, deadlines and penalties with the page and exact words |
| 17 | [Onboarding Guide](agents/17-onboarding-guide/README.md) | Plans the first week from your handbook and answers questions with the source |
| 18 | [Expense Analyst](agents/18-expense-analyst/README.md) | Checks expenses and receipts against the policy with exact calculations |
| 19 | [Smart FAQ](agents/19-smart-faq/README.md) | Answers customers only with what your documents say, and shows the proof |
| 20 | [Returns Assistant](agents/20-returns-assistant/README.md) | Applies the return policy and EU rules, and drafts the reply. It never refunds |

## Try it in two minutes

You need Python 3.11 or newer. This mode is free and needs no keys.

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python -m microagents list
python -m microagents run 09
python -m pytest
```

For real use, n8n and Docker, follow [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## One shape for every answer

```json
{
  "contract": "1.0",
  "agent_id": "09",
  "mode": "mock",
  "status": "needs_review",
  "result": {},
  "report_markdown": "# Payment reminders",
  "evidence": [],
  "warnings": [],
  "human_review": {"required": true, "reasons": []},
  "usage": {"model": "mock", "ai_calls": 1, "estimated_cost_usd": 0.0},
  "duration_ms": 12,
  "error": null
}
```

| Status | Meaning |
| --- | --- |
| `ok` | Finished, nothing special found |
| `needs_review` | Finished, but a person must look at the reasons first |
| `rejected_input` | The input was wrong. Usually nothing was spent |
| `error` | A service failed. `error.retryable` tells if trying again can help |

## What is in this repository

| Folder | Content |
| --- | --- |
| `microagents/` | The Python code: shared core, 20 agents, API and command line |
| `agents/` | A guide and an example input for each agent |
| `n8n/connected/` | 20 workflows that use the Python service. All checks are active |
| `n8n/standalone/` | 20 simpler workflows that need only n8n. They do not have the repairs of version 1.2.0 |
| `trials/` | One harder, realistic input with traps for each agent, and what a good answer looks like |
| `tests/` | Automated tests |
| `docs/` | Everything else, starting with [ECOSYSTEM.md](docs/ECOSYSTEM.md) |
| `scripts/` | Builds the connected workflows and the agent guides |

## Documents

[Ecosystem](docs/ECOSYSTEM.md) · [Audit](docs/AUDIT.md) · [Security](docs/SECURITY.md) · [Deployment](docs/DEPLOYMENT.md) · [Test report](docs/TEST_REPORT.md) · [Readiness](docs/READINESS.md) · [Changelog](CHANGELOG.md)
