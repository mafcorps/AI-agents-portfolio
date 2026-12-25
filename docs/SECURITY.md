# Security report

Date: 24 December 2026. This is a review by the developer with automated tests. It is not an external penetration test.

## Urgent: replace the old Tavily key

A real Tavily key was inside the original workflows 02 and 05 and is still in the git history. This branch no longer contains it in its current files. Deleting a file does not delete the history, so **the key must be revoked** at [app.tavily.com](https://app.tavily.com).

After that, cleaning the history is optional. It rewrites the shared history and cannot be undone easily, so it was not done.

## Protection in place

| Risk | Protection | Tested |
| --- | --- | --- |
| Keys in files | Keys only in `.env` or n8n credentials. A test searches the workflows | Yes |
| Orders hidden in a document, review or website | Marked as content, detected, flagged, and the answer is checked by code | Yes, with simulated AI |
| Invented facts, prices or promises | Quotes and numbers are compared with the source | Yes |
| Strangers using the API | Password in `X-API-Key`. Without a password only this computer can connect | Yes |
| Too many or repeated requests | 60 per minute per address, and `Idempotency-Key` | Yes |
| Very large or broken files | 10 MB per file, 80 MB per request, 300 pages | Yes |
| Links to private network addresses | Refused before opening | Yes |
| Dangerous code in a result page | All text is escaped, and only web links are allowed | Yes, in n8n |
| Personal data in logs | Logs keep only numbers and codes | Yes |
| Endless costs | Maximum number of AI calls per run | Yes |

## What is not solved

- **Hidden orders can never be blocked completely.** That is why a person checks results before they are sent.
- One password is shared by everyone. There are no user accounts and no limits per customer.
- The limits per minute and the memory of repeated requests are lost when the service restarts, and are not shared between several servers.
- There is no HTTPS inside the service. Put a proxy such as Caddy in front of it on the internet.
- n8n keeps its own history of runs, including the content. Set a short retention time.
- The n8n forms have no password. Keep them on your own computer, or turn on form authentication.
- Dependencies are limited by version range, not locked.

## Personal data

- Text goes to OpenAI. Search terms go to Tavily. Article links in agent 03 go to Jina.
- Sign data agreements and write a privacy text before using customer data.
- **Agent 14:** recruitment is high-risk under the EU AI Act, and those duties apply from 2 December 2027. The GDPR applies now. The agent never rejects a candidate, but a ranking can still influence people. It needs a legal review and a bias test.
- **Agent 15:** ask everyone before recording a meeting.

## Report a problem

Do not write keys or customer data in a public issue. Contact the owner directly.
