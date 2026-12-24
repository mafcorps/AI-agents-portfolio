# Readiness

**No agent is production-ready yet.** The code is complete and passes the simulated tests. The real AI was never called, because there is no OpenAI key. An agent needs a verified AI connection before it can be called production-ready.

## Score

The maximum without a real key is 75 of 100.

| # | Agent | Score | Development complete | Mock tested | Real API tested | Production validated | Commercially validated | Next gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | AI Ad Copywriter | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 02 | Content Pulse | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 03 | ContentForge | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 04 | Local SEO Optimizer | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 05 | Lead Detective | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 06 | ProposalCraft | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 07 | Objection Manager | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 08 | Technical Translator | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 09 | The Polite Debt Collector | 70 | Yes | Yes | **No** | **No** | **No** | Direct connection to accounting software |
| 10 | Crisis Feedback Manager | 70 | Yes | Yes | **No** | **No** | **No** | Automatic watching of review sites |
| 11 | Clip Finder | 70 | Yes | Yes | **No** | **No** | **No** | Transcription test with real audio |
| 12 | Buying Signal Hunter | 70 | Yes | Yes | **No** | **No** | **No** | A schedule and an alert |
| 13 | Form Qualifier | 70 | Yes | Yes | **No** | **No** | **No** | Connection to a real website form |
| 14 | CV Screener | 70 | Yes | Yes | **No** | **No** | **No** | Legal review and a bias test |
| 15 | Meeting Facilitator | 70 | Yes | Yes | **No** | **No** | **No** | Real audio, Trello and Notion tests |
| 16 | Contract Auditor | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 17 | Onboarding Guide | 75 | Yes | Yes | **No** | **No** | **No** | Real AI test |
| 18 | Expense Analyst | 70 | Yes | Yes | **No** | **No** | **No** | Photo reading test with real receipts |
| 19 | Smart FAQ | 70 | Yes | Yes | **No** | **No** | **No** | Chat window for a website |
| 20 | Returns Assistant | 70 | Yes | Yes | **No** | **No** | **No** | Postage labels and a shop connection |

How the score works: Core function (25), Input checks and errors (10), Simulated tests (15), n8n workflow (10), Security (10), Documentation (5), Real AI tests (15), Real use (5), Paying customer (5). An agent loses 5 points in the core function when part of the plan is still missing.

## When is an agent production-ready?

1. `pytest -m real_api` passes for that agent.
2. A person reads 20 real or realistic results and finds no serious mistake.
3. The cost is measured, not only estimated.
4. Data agreements and a privacy text are ready.
5. Agent 14 also needs a legal review and a bias test. Agent 16 needs its warning checked by a lawyer.

## Missing keys and services

| What | For | Cost | Who |
| --- | --- | --- | --- |
| OpenAI key with credit | All 20 | Paid by use | Owner |
| New Tavily key | 05 and 12 always. 01 and 02 optional | 1,000 credits a month are free | Owner |
| n8n | Forms. The API works without it | Free on your own computer with Docker | Owner |
| GitHub access | To push this branch | Free | Owner |
| Trello or Notion token | 15, optional | Free | Owner |
| Review sites, accounting software, web shop and postage | Extra functions of 09, 10 and 20 | Depends | Later |

## Actions for the owner, in this order

1. Delete the old Tavily key and create a new one. See [SECURITY.md](SECURITY.md).
2. Create an OpenAI key with a low monthly limit.
3. Fill in `.env` and run the real tests. See [DEPLOYMENT.md](DEPLOYMENT.md).
4. Push the `develop` branch and open a pull request.
5. Choose one agent and show it to three possible customers.
