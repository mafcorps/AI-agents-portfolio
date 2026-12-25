# Audit of the 20 agents

Date: 24 December 2026.

**9 of the 10 original workflows lost information that the user typed in the form.** The AI wrote convincing answers without it, so the mistake was easy to miss. All of them are repaired.

## How it was checked

Agents 01 to 10 were imported without changes into a local n8n 2.50.20. Each form was filled in with a unique marker in every field. A simulated AI recorded what arrived. The originals are kept in the git tag `original-2026-11`.

Agents 11 to 20 were first built on 24 December 2026 as simple workflows, and compared with the planned functions.

## Agents 01 to 10

| # | What the AI never received | Other problems |
| --- | --- | --- |
| 01 | All seven form fields. Only the web research arrived | The model `gpt-5-mini` was switched off on 11 December 2026 |
| 02 | Description, products, audience, platforms, tone, objective and extra information | A real Tavily key was in the file |
| 03 | Brand, product and the pasted article | Called the AI even without an article |
| 04 | Google profile link, website and competitors | |
| 05 | All nine form fields | A real Tavily key was in the file |
| 06 | Additional requirements | The AI could change prices |
| 07 | Customer or company name | |
| 08 | Specialisation, glossary, style and instructions | Called the AI for a PDF without text |
| 09 | Additional instructions | Showed only one reminder when two were due. Showed nothing when none were due |
| 10 | Nothing was lost | Nothing stopped promises that nobody had authorised |

## Agents 11 to 20, first version

| # | What was missing against the plan | Now |
| --- | --- | --- |
| 11 | Audio, subtitle files, and a check of the times | Done. Audio only tested with simulated AI |
| 12 | Several searches, and fixed points for buying intent | Done. A schedule is still missing |
| 13 | Own weights, and an address for a website form | Done. No real website is connected |
| 14 | Removing personal details, proof for each requirement, one call per CV | Done. Legal review is still missing |
| 15 | Audio, real dates, and tasks for Trello or Notion | Done. Sending was not tested with real accounts |
| 16 | Page numbers, and checking that each clause exists | Done |
| 17 | Sources, and a real conversation | Done |
| 18 | Photos of receipts, categories and currencies | Done. Photos only tested with simulated AI |
| 19 | Search in documents, and proof for each answer | Done. A chat window is still missing |
| 20 | EU rules, and protection against refund promises | Done. Postage labels are still missing |

## Problems shared by all

| Problem | Solution |
| --- | --- |
| The model was fixed in each file. OpenAI switches off `gpt-4.1` and `gpt-4.1-mini` on 14 January 2027 | One setting. The default is `gpt-6-luna` |
| No automated tests | See [TEST_REPORT.md](TEST_REPORT.md) |
| Free text answers that other systems cannot read | One fixed structure for all |
| No clear message when a service fails | Error codes, retries and time limits |
| No protection against orders hidden in documents | Detection, separation and checks after the AI |
| No costs and no logs | Both in every run |
| Only agent 01 was in the main README | All 20 have a guide |

## Overlap

No agent is a copy of another. 01, 02 and 03 all write marketing text, and 05 and 12 both search for companies. They answer different questions, so they stay separate and share the same code.

## Sources

- [OpenAI deprecations](https://developers.openai.com/api/docs/deprecations)
- [Tavily credits](https://docs.tavily.com/documentation/api-credits)
