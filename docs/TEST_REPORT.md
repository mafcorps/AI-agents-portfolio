# Test report

Date: 25 December 2026, version 1.2.2. Python 3.13 on Linux, n8n 2.50.20.

**Everything passes with simulated AI. Version 1.1.0 gave 20 useful answers with the real AI, with one made-up example each. Version 1.2.0 answered 20 harder trials, and 11 of those answers were not good enough to sell. Version 1.2.1 repaired them, and a second run confirmed it, except for one lost decision in 15. Version 1.2.2 repairs that and was not run with the real AI.** Nothing was tested with a real customer.

## Results

| Test | Result | Kind |
| --- | --- | --- |
| Automated tests | 911 passed, 0 failed, 20 skipped | Simulated |
| Code used by the tests | 97% of 3,002 statements | Simulated |
| Installation in a clean environment, then all tests | Passed | Simulated |
| The 20 example inputs from the command line | 20 of 20 | Simulated |
| Standalone workflows in n8n, version 1.0.0 | 20 of 20. Every form field reached the AI | n8n was real, the AI was simulated |
| Connected workflows in n8n, version 1.0.0 | 20 of 20 | n8n was real, the AI was simulated |
| Agent 09 with two late invoices, and with none | Two emails, and a clear message | Same |
| Page with dangerous code in the input | The code was shown as text or removed | Same |
| Service switched off | Clear message | Same |
| First run with the real AI, version 1.0.0 | 19 of 20 answered, 04 failed | Real |
| Second run with the real AI, version 1.1.0 | 20 of 20 answered | Real |
| Agent 04 with the public facts of a real cafe, version 1.1.0 | Answered, invented nothing, but not good enough to hand over | Real |
| The same 20 inputs, version 1.2.1 | 20 of 20 answered. One serious mistake left (15), and 12 found no signal again. Cost: 0.11 USD | Real |
| The 20 harder inputs in `trials/`, version 1.2.0 | 20 of 20 answered, 9 good after a person reads them, 11 not good enough. Cost: 0.11 USD | Real |

The 20 skipped tests are the ones that need real keys, one for each agent.

## First run with the real AI

25 December 2026, on the owner's Mac, with `gpt-6-luna` and Tavily. One made-up example for each agent. All of it together cost about 0.11 USD.

| # | What went wrong | Repair in 1.1.0 |
| --- | --- | --- |
| All | The AI could not see how many items a list needs | The limits are now in the request, and extra items are cut |
| 04 | The answer did not follow the format. Most likely the same cause | Limits added, and errors now say what was wrong |
| 05 | Used facts about other companies, and told the contact that we could not verify them | Those facts are left out, and such messages are flagged |
| 08 | Wrote 6.5 in Portuguese instead of 6,5 | Decimals follow the target language |
| 11 | Found no clip, because the example text was meaningless | A real example, and a clear message when there is no clip |
| 16 | Said that price changes and governing law were not mentioned | Better search words, and found risks count as mentioned |
| 17 | Vague activities, and "Not specified in the handbook" in every row | Clearer instructions |
| 18 | Gave no questions to send | Clearer instructions. Code writes a question when the AI does not |

The second run on the same day, with version 1.1.0, confirmed all of these repairs. It also cost about 0.11 USD. All answers were read once by the developer and had no serious mistake. Small points that remain:

- 05 found nothing about its made-up company, so research on a real company was not proven
- 12 found no signal for its example, so a real signal was not proven
- 10 can repeat what a customer claims as if it were a fact. Read the public reply before you post it

## What the tests cover

- **Every agent:** normal use, empty input, wrong types, unknown fields, time-out, rate limit, invalid AI answers, recovery, hidden orders and missing keys
- **Each agent's own rules:** for example invented quotes, wrong amounts, limits, duplicates, dates and forbidden promises
- **API:** password, limits, repeated requests, very large requests and broken JSON
- **Files:** scans, empty files, wrong formats and different separators
- **Repository:** no keys, complete workflows, complete guides and working links

## Not tested

- The small repairs of version 1.2.2 with the real AI
- A real buying signal with agent 12. Two searches found none
- Real AI answers with real customer texts, and more than one example
- Real audio and photos of receipts
- Sending tasks to real Trello or Notion accounts
- Docker
- Many users at the same time

## Mistakes found and repaired during testing

- An empty number field in n8n arrived as 0
- Text copied from a PDF did not match its quote because of line breaks
- Amounts such as 1.250 can mean two things. They now go to a person
- Uploaded files got lost in the first version of agents 14, 16, 17 and 18

## Run them again

```bash
python -m pytest                       # free
python -m pytest -m real_api           # needs keys and MICROAGENTS_MODE=real, costs money
```
