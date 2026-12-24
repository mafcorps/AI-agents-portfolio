# Test report

Date: 24 December 2026. Python 3.13 on Linux, n8n 2.50.20.

**Everything passes with simulated AI. Nothing was tested with a real AI, a real search or a real customer.**

## Results

| Test | Result | Kind |
| --- | --- | --- |
| Automated tests | 789 passed, 0 failed, 20 skipped | Simulated |
| Code used by the tests | 94% of 2,843 statements | Simulated |
| Installation in a clean environment, then all tests | Passed | Simulated |
| The 20 example inputs from the command line | 20 of 20 | Simulated |
| Standalone workflows in n8n | 20 of 20. Every form field reached the AI | n8n was real, the AI was simulated |
| Connected workflows in n8n | 20 of 20 | n8n was real, the AI was simulated |
| Agent 09 with two late invoices, and with none | Two emails, and a clear message | Same |
| Page with dangerous code in the input | The code was shown as text or removed | Same |
| Service switched off | Clear message | Same |
| Real AI tests | **Skipped, no key** | Real |

The 20 skipped tests are the ones that need real keys, one for each agent.

## What the tests cover

- **Every agent:** normal use, empty input, wrong types, unknown fields, time-out, rate limit, invalid AI answers, recovery, hidden orders and missing keys
- **Each agent's own rules:** for example invented quotes, wrong amounts, limits, duplicates, dates and forbidden promises
- **API:** password, limits, repeated requests, very large requests and broken JSON
- **Files:** scans, empty files, wrong formats and different separators
- **Repository:** no keys, complete workflows, complete guides and working links

## Not tested

- Quality of real AI answers with `gpt-6-luna`
- Real Tavily results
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
