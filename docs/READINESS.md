# Readiness

**No agent is production-ready yet.** The code is complete and passes the simulated tests. On 25 December 2026 all 20 agents were tried with the real AI, on one easy and one hard example each, and repaired. Agent 12 found no real signal in any run, so its main function is not proven. Two examples are not enough to trust an agent without a person who reads every result.

## Score

| # | Agent | Score | Development complete | Mock tested | Real API tested | Production validated | Commercially validated | Next gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | AI Ad Copywriter | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 02 | Content Pulse | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 03 | ContentForge | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 04 | Local SEO Optimizer | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 05 | Lead Detective | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 06 | ProposalCraft | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 07 | Objection Manager | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 08 | Technical Translator | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 09 | The Polite Debt Collector | 75 | Yes | Yes | Two examples | **No** | **No** | Direct connection to accounting software |
| 10 | Crisis Feedback Manager | 75 | Yes | Yes | Two examples | **No** | **No** | Automatic watching of review sites |
| 11 | Clip Finder | 75 | Yes | Yes | Two examples | **No** | **No** | Transcription test with real audio |
| 12 | Buying Signal Hunter | 75 | Yes | Yes | Two examples | **No** | **No** | A schedule and an alert |
| 13 | Form Qualifier | 75 | Yes | Yes | Two examples | **No** | **No** | Connection to a real website form |
| 14 | CV Screener | 75 | Yes | Yes | Two examples | **No** | **No** | Legal review and a bias test |
| 15 | Meeting Facilitator | 75 | Yes | Yes | Two examples | **No** | **No** | Real audio, Trello and Notion tests |
| 16 | Contract Auditor | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 17 | Onboarding Guide | 80 | Yes | Yes | Two examples | **No** | **No** | More real AI tests |
| 18 | Expense Analyst | 75 | Yes | Yes | Two examples | **No** | **No** | Photo reading test with real receipts |
| 19 | Smart FAQ | 75 | Yes | Yes | Two examples | **No** | **No** | Chat window for a website |
| 20 | Returns Assistant | 75 | Yes | Yes | Two examples | **No** | **No** | Postage labels and a shop connection |

How the score works: Core function (25), Input checks and errors (10), Simulated tests (15), n8n workflow (10), Security (10), Documentation (5), Real AI tests (15), Real use (5), Paying customer (5). A good answer to a few examples with the real AI gives 5 of the 15 points. An agent loses 5 points in the core function when part of the plan is still missing.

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

1. Run the harder trials in [trials](../trials/README.md) with the real AI and read the answers.
2. Push the `develop` branch and open a pull request.
3. Try one agent with real texts and read 20 results.
4. Choose one agent and show it to three possible customers.
