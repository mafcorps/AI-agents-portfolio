# Changelog

## 1.2.2 - 25 December 2026, branch `develop`

The second run of the harder trials, with version 1.2.1, confirmed the repairs. Three points were left:

- 15 lost a real decision, because the AI joined the words of two people in one quote. Each part is now checked on its own, and a decision without proof always asks for review
- 08 knows that 1 500, 1.500 and 1,500 can be the same number
- 04 no longer writes words from the form, such as "physical store"

## 1.2.1 - 25 December 2026, branch `develop`

Repairs after the 20 harder trials with the real AI. All 20 answered. 11 answers had something a customer would not accept.

- Portuguese always means European Portuguese. 08 had answered in Brazilian Portuguese
- 09 gives the AI amounts, dates and days in the language of the reader. It had written "7 days overdue" in a Portuguese email
- 14 did not see the hidden order in a CV. The search for hidden orders now knows more sentences
- 10 keeps health details out of the public reply. 20 checks that a dangerous item gets safety advice
- 12 searched the wrong year. It now gets real dates
- 15 understands "day 30". 08 knows that 1,500 and 1.500 can be the same number
- 02 may use safe general knowledge, because the scripts had no content. New list of questions for the owner
- 03, 04, 05, 06, 13 and 17 have better instructions
- Fixed reasons and answers are also in Portuguese and Dutch

## 1.2.0 - 25 December 2026, branch `develop`

A review of all 20 real answers, as if a customer had paid for them, and the first run about a real business. The repairs pass the simulated tests. They still need a run with the real AI.

- 04 separates "missing" from "not checked", writes the profile description, and asks for varied searches and posts. The new field `missing` lists what was checked and is absent
- 09 never reminds about an invoice that another row calls paid or disputed, keeps the level of repeated invoices, and shows unclear amounts as written
- 18 leaves amounts that can be read in two ways out of the total
- 06 writes "300 EUR", and flags internal doubts in the part for the client
- 02 flags notes that slipped into a script. 13 no longer calls an unknown answer a contradiction
- 01 and 05 no longer list pages that were only read. 07 and 10 have extra checks
- Titles and labels follow the language in Portuguese and Dutch
- `trials/` has a harder, realistic input with traps for each agent
- The standalone n8n workflows did not change. Use the connected ones to get these repairs

## 1.1.0 - 25 December 2026, branch `develop`

Repairs after the first run with the real AI, confirmed in a second run. Details are in [docs/TEST_REPORT.md](docs/TEST_REPORT.md).

- The AI now sees the limits of every list. Agent 04 failed without them
- 05 no longer uses facts about another company with a similar name
- 18 always gives a question for each flagged expense
- 16 no longer calls a topic missing when a clause about it was found
- 08, 11 and 17 have better instructions or examples

## 1.0.0 - 24 December 2026, branch `develop`

**Added**
- Shared Python core, API and command line for all 20 agents
- Agents 11 to 20
- Automated tests, and separate tests for the real AI
- 20 connected and 20 standalone n8n workflows
- A guide for every agent, and the documents in `docs/`

**Fixed**
- Form information that never reached the AI in 9 of the 10 original workflows
- Agent 09 showed only one reminder when several were due
- Agents 03 and 08 called the AI without any text

**Changed**
- The default model is `gpt-6-luna`, because OpenAI switches off `gpt-4.1` on 14 January 2027
- The original workflows moved out of the main folder. They are in the git tag `original-2026-11`

**Security**
- Tavily keys removed from the workflows. The old key is still in the history and must be revoked

**Not done**
- Tests with audio, photos, Trello, Notion and Docker
