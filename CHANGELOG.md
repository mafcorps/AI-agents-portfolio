# Changelog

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
