"""Builds agents/<id>-<name>/README.md and example-input.json and docs/READINESS.md.

    python scripts/build_docs.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from microagents.core.costs import estimate  # noqa: E402
from microagents.core.text import bullets, table  # noqa: E402
from microagents.registry import AGENTS  # noqa: E402

# problem, customer, features, limits, commercial use,
# typical run (input tokens, output tokens including reasoning, search credits, what it is),
# what is still missing in the function itself (empty = nothing)
D = {
"01": ("Small businesses write ads that break the limits of the platform or promise things they do not offer.", "Local shops, freelancers and small agencies", ["5 ads for each platform you choose", "Counts the characters of every Google headline and description", "Flags numbers that you did not supply"], ["Does not publish ads or manage budgets", "Does not predict results"], "A one-off ad pack, or part of a monthly service", (2500, 4500, 1, "10 ads with one basic search"), ""),
"02": ("Owners know they should post, but do not know what.", "Local businesses and creators", ["7, 14 or 30 complete days with scripts", "Every trend needs a link", "Never skips a day: it asks again or fails"], ["Does not publish or schedule", "Trends are only as good as the search"], "A monthly content plan", (16000, 22000, 2, "30 days in four calls"), ""),
"03": ("A good article is used once and forgotten.", "Companies with a blog, consultants and agencies", ["Thread, carousel and email from one article", "Checks numbers, links and quotes against the article", "Checks that your call to action is there, word for word"], ["Reads one public article at a time", "Links are opened by a third-party reader (Jina)"], "Pay per article, or a monthly bundle", (3500, 4500, 0, "an article of 1,500 words"), ""),
"04": ("Local businesses lose customers because their Google profile is incomplete.", "Restaurants, salons, shops and trades", ["Completeness score from fixed rules", "10 search terms, 4 posts and 3 reply templates", "Review themes only with a real quote"], ["Does not open the Google profile. You copy the data", "No search volumes and no ranking promise"], "The working tool behind a paid profile clean-up service", (2500, 4500, 0, "a profile with 10 reviews"), ""),
"05": ("Preparing a personal first contact takes too long.", "Freelancers and B2B sales teams", ["Two searches with sources", "Facts without a real quote are removed", "Separates proof from hypothesis"], ["Does not open LinkedIn and does not send messages", "Companies with common names need a person to check"], "Pay per lead report", (8000, 3500, 4, "one company, two advanced searches"), ""),
"06": ("Proposals take hours and often promise too much.", "Freelancers and small service companies", ["Price, time and terms come only from you", "Marks each deliverable as confirmed or proposed", "Separate internal notes with risks"], ["Exports text, not a signed PDF", "Not a contract"], "Monthly plan for freelancers", (2500, 3500, 0, "a briefing of one page"), ""),
"07": ("Salespeople improvise when a customer objects.", "Small sales teams", ["Three different strategies", "Confidence is limited by the proof in your own history", "No pressure and no invented numbers"], ["Does not learn by itself from new sales"], "Add-on for a sales package", (2000, 2500, 0, "one objection with 10 past cases"), ""),
"08": ("Technical translations lose numbers, warnings or agreed terms.", "Manufacturers, importers and technical writers", ["Splits long documents without losing text", "Compares every number with the original", "Checks your glossary"], ["Not a certified translation", "Text only: the layout of the PDF is lost", "Numbers written as words are not compared"], "Pay per page, with human review", (12000, 16000, 0, "a document of 10 pages"), ""),
"09": ("Small companies are paid late because reminding customers is unpleasant and easy to forget.", "Freelancers and small companies that send invoices", ["Fixed rules decide who gets a reminder", "Finds duplicates, disputes, bad dates and unclear amounts", "Checks amount, number and tone of every email"], ["Reads a CSV. It is not connected to accounting software", "Only for your own invoices. Collecting for others can need a licence", "Does not send emails"], "Monthly plan, based on the number of invoices", (3000, 4500, 0, "15 reminders"), "Direct connection to accounting software"),
"10": ("One bad answer to a bad review costs customers.", "Restaurants, hotels, clinics and shops", ["Minimum severity from fixed rules", "Blocks promises that nobody authorised", "Finds repeated complaints with proof"], ["You paste the review. It does not watch Google or Trustpilot yet", "Does not publish replies"], "Monthly plan together with the Google profile service", (2000, 2000, 0, "one review"), "Automatic watching of review sites"),
"11": ("Finding good Shorts in a long video takes hours.", "Podcasters, coaches and video editors", ["Reads SRT, VTT and lines with times", "Times come from the transcript, never from the AI", "Removes overlapping clips and wrong lengths"], ["Does not cut the video", "Audio is transcribed without times, because the current OpenAI model does not give them"], "Pay per video", (14000, 5000, 0, "a video of one hour"), "Transcription test with real audio"),
"12": ("Sales teams mistake growth news for buying intent.", "B2B companies with a clear niche", ["Three searches with sources", "Points come from fixed rules: growth alone never scores high", "Scheduled runs can show only new signals"], ["Sees only public pages that Tavily finds", "Does not watch social networks", "Dates are missing on some pages"], "Weekly report by subscription", (13000, 4000, 6, "one market, three advanced searches"), "A schedule and an alert"),
"13": ("Teams answer new enquiries late and in the wrong order.", "Service companies with a contact form", ["The same answers always give the same score", "You set the weights", "Reads missing answers from the message only with proof"], ["Your website must send the form to the API", "It does not check if the company exists"], "Monthly plan, installed on the customer's website", (2000, 1500, 0, "one enquiry"), "Connection to a real website form"),
"14": ("Comparing many CVs fairly takes days.", "Small companies that hire now and then", ["One separate AI call per CV", "Personal details are removed first", "Each requirement needs a quote. Ties share a position", "Refuses requirements that may discriminate"], ["Recruitment is a high-risk use in the EU AI Act. The duties for these systems apply from 2 December 2027", "Needs a legal basis, information for candidates and deletion rules under the GDPR", "Names in the text are not removed", "Cannot read scans"], "Do not sell before a legal review", (40000, 24000, 0, "20 CVs"), "Legal review and a bias test"),
"15": ("Decisions get lost after a meeting.", "Teams and associations", ["Decisions and tasks need a quote", "Fixed rules turn \"by Friday\" into a date, and never guess \"next Friday\"", "Prepares tasks for Trello or Notion and sends them only with approval"], ["Audio has no speaker names", "Ask everyone before you record"], "Add-on for a team package", (12000, 3500, 0, "a meeting of one hour"), "Real audio, Trello and Notion tests"),
"16": ("People sign contracts without seeing the renewal or the penalty.", "Freelancers, tenants and small companies", ["Every risk has the exact words and the page", "Invented clauses are removed", "Reads long contracts in parts, without skipping pages"], ["Not legal advice", "Cannot read scans", "\"Topics not mentioned\" looks for usual words in English, Portuguese and Dutch"], "Pay per contract, with a clear warning", (18000, 5000, 0, "a contract of 20 pages"), ""),
"17": ("New colleagues ask the same questions and miss important rules.", "Cafes, shops and small teams with a handbook", ["Plan with real working days", "Shows what comes from the handbook and what is a suggestion", "Question mode that remembers the conversation you send"], ["Does not know public holidays", "Only as good as the handbook"], "Set-up fee plus a small monthly plan", (16000, 4500, 0, "a handbook of 25 pages"), ""),
"18": ("Mistakes in expenses are found late, or never.", "Small companies without an expense tool", ["Exact calculations, never by the AI", "Limits, receipts, duplicates, dates and currencies", "Categories by rules first, AI second", "Reads photos of receipts"], ["Photos were tested only with a simulated AI", "Limits are per expense, not per day", "Not tax advice"], "Monthly plan, based on the number of employees", (6000, 4000, 0, "100 expenses, 15 with a question"), "Photo reading test with real receipts"),
"19": ("Chatbots invent answers, and businesses are afraid to use them.", "Shops and service companies with repeated questions", ["Searches your documents first", "No real quote means no answer", "Says so when documents contradict each other", "Marks questions about safety, health and money"], ["Search by words: a question with very different words may not be found", "The chat window for the website is not included"], "Monthly plan per website", (2500, 900, 0, "one question"), "Chat window for a website"),
"20": ("Return requests take time, and a wrong refusal can break consumer law.", "Small online shops", ["Fixed rules decide, the AI only writes", "Protects the 14-day right of withdrawal in the EU", "Faulty, wrong and dangerous items always go to a person", "Never promises a refund"], ["Does not create postage labels", "Only covers the main EU rules. National rules can give more rights"], "Monthly plan for online shops", (1800, 1200, 0, "one request"), "Postage labels and a shop connection"),
}


# The run of 25 December 2026 with gpt-6-luna. One made-up example for each agent.
REAL_NOTE = {"04": "The first run with the real AI failed. Repaired, but not tested again yet.",
             "11": "The real AI answered, but the example had no useful clip. New example, not tested again yet."}


def slug(a):
    return f"{a.id}-" + re.sub(r"[^a-z0-9]+", "-", a.name.lower()).strip("-")


def readiness(i):
    """Same rule for every agent. 100 needs real AI tests, real use and a paying customer."""
    parts = {"Core function (25)": 25 - (5 if D[i][6] else 0), "Input checks and errors (10)": 10, "Simulated tests (15)": 15, "n8n workflow (10)": 10, "Security (10)": 10, "Documentation (5)": 5, "Real AI tests (15)": 0 if i in REAL_NOTE else 5, "Real use (5)": 0, "Paying customer (5)": 0}
    return parts, sum(parts.values())


def fields(a):
    rows = []
    for k, f in a.Input.model_json_schema()["properties"].items():
        req = "Yes" if k in a.Input.model_json_schema().get("required", []) else "No"
        t = f.get("type") or ("choice" if "enum" in f else "file" if "$ref" in str(f) and "File" in str(f) else "object")
        if "enum" in f:
            t = "one of: " + ", ".join(map(str, f["enum"]))
        elif f.get("type") == "array":
            t = "list of files" if "FileInput" in str(f["items"]) else "list"
        elif "anyOf" in f:
            t = "file" if "FileInput" in str(f) else "date" if "date" in str(f) else "choice" if "enum" in str(f) else "number"
        elif f.get("format"):
            t = f["format"]
        rows.append([f"`{k}`", t, req, f.get("description", "")])
    return table(["Field", "Type", "Required", "Notes"], rows)


def output_fields(a):
    return ", ".join(f"`{k}`" for k in a.Output.model_json_schema()["properties"])


def readme(a):
    i = a.id
    problem, customer, feats, limits, use, (ti, to, sc, what), missing = D[i]
    luna, terra = estimate("gpt-6-luna", ti, to, sc), estimate("gpt-6.1-terra", ti, to, sc)
    keys = "- `OPENAI_API_KEY`: always\n" + ("- `TAVILY_API_KEY`: " + ("optional, for market context\n" if "optional" in str(a.needs) else "always\n") if "search" in str(a.needs) else "")
    if i == "15":
        keys += "- `TRELLO_KEY` and `TRELLO_TOKEN`, or `NOTION_TOKEN`: optional, to send tasks\n"
    return "\n\n".join([
        f"# {i}. {a.name}", f"**{a.tagline}.**", "Status: **development complete, tested with simulated AI. " + (REAL_NOTE.get(i) or "One run with the real AI worked, with version 1.0.0.") + "** Not ready for customers." + (f" Next step after that: {missing[0].lower() + missing[1:]}." if missing else ""),
        f"## The problem\n\n{problem}\n\nMade for: {customer[0].lower() + customer[1:] if not customer.startswith('B2B') else customer}.", "## Features\n\n" + bullets(feats),
        "## Architecture\n\n1. Checks the input. Wrong input is refused before any cost.\n2. Fixed rules prepare the data and take every decision that can be a rule.\n3. The AI answers in a fixed structure. An invalid answer gets one correction, then the run fails.\n4. The answer is checked again: quotes, numbers, limits and forbidden promises.\n5. You get a result, a report and the reasons for human review.",
        f"Code: [`microagents/agents/{a.__module__.split('.')[-1]}.py`](../../microagents/agents/{a.__module__.split('.')[-1]}.py)", "## Input\n\n" + fields(a) + "\n\nFiles are sent as `{\"filename\": \"a.pdf\", \"content_base64\": \"...\"}`, up to 10 MB each.",
        f"## Output\n\nEvery agent returns the same outer shape: `status`, `result`, `report_markdown`, `evidence`, `warnings`, `human_review`, `usage` and `error`. See the [main README](../../README.md#one-shape-for-every-answer).\n\nThe AI part of `result` has: {output_fields(a)}. Values calculated by fixed rules are added next to them.",
        "## API requirements\n\nFor real use. The simulated mode needs no keys.\n\n" + keys.rstrip(),
        "## Installation and configuration\n\n```bash\npip install -e \".[api]\"\ncp .env.example .env\n```\n\nFill in `.env`. The full guide is [docs/DEPLOYMENT.md](../../docs/DEPLOYMENT.md).",
        f"## Run it\n\n```bash\npython -m microagents run {i}                         # built-in example\npython -m microagents run {i} my-input.json           # your own input\n```\n\n```bash\ncurl -X POST http://127.0.0.1:8020/v1/agents/{i}/run \\\n  -H \"X-API-Key: $SERVICE_API_KEY\" -H \"Content-Type: application/json\" \\\n  -d @agents/{slug(a)}/example-input.json\n```\n\nIn n8n, import `n8n/connected/Agent {i} - {a.name}.json`, or the version without the service from `n8n/standalone`.",
        f"## Tests\n\n```bash\npython -m pytest -k \"{i}\"                              # free, simulated AI\nMICROAGENTS_MODE=real python -m pytest -m real_api -k \"{i}\"   # real AI, costs money\n```",
        "## Security and human review\n\n- Text from customers, files and websites is treated as content. Attempts to give orders to the AI are flagged.\n- The log keeps numbers only, never the content.\n- The input goes to OpenAI" + (" and the search terms go to Tavily" if "search" in str(a.needs) else "") + ". Tell your customers, and sign the data agreements before you use personal data.\n- A person must check every result" + (f". {a.always_review}" if a.always_review else "") + ".",
        "## Limits\n\n" + bullets(limits), f"## Estimated cost\n\nFor {what}: about **{luna:.4f} USD** with `gpt-6-luna`, or {terra:.3f} USD with `gpt-6.1-terra`.\n\nThis is a calculation with {ti:,} input tokens, {to:,} output tokens and {sc} search credits, at the prices of 24 December 2026. It was not measured. Your server and your time are not included.",
        f"## Commercial use\n\n{use}. This is an idea, not proven demand."]) + "\n"


def main():
    for a in AGENTS.values():
        d = ROOT / "agents" / slug(a)
        d.mkdir(parents=True, exist_ok=True)
        (d / "README.md").write_text(readme(a), encoding="utf-8")
        (d / "example-input.json").write_text(json.dumps(a.example(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    rows = [[a.id, a.name, readiness(i)[1], "Yes", "Yes", "**No**" if i in REAL_NOTE else "One run", "**No**", "**No**", D[i][6] or "More real AI tests"] for i, a in AGENTS.items()]
    parts = list(readiness("01")[0])
    (ROOT / "docs" / "READINESS.md").write_text("\n\n".join([
        "# Readiness", "**No agent is production-ready yet.** The code is complete and passes the simulated tests. On 25 December 2026 each agent ran once with the real AI, with a made-up example. 18 gave a useful result, 04 failed and 11 found no clip. One run is not enough to trust an agent with customers.",
        "## Score", "" + table(["#", "Agent", "Score", "Development complete", "Mock tested", "Real API tested", "Production validated", "Commercially validated", "Next gap"], rows),
        "How the score works: " + ", ".join(p for p in parts) + ". One good run with the real AI gives 5 of the 15 points. An agent loses 5 points in the core function when part of the plan is still missing.",
        "## When is an agent production-ready?\n\n1. `pytest -m real_api` passes for that agent.\n2. A person reads 20 real or realistic results and finds no serious mistake.\n3. The cost is measured, not only estimated.\n4. Data agreements and a privacy text are ready.\n5. Agent 14 also needs a legal review and a bias test. Agent 16 needs its warning checked by a lawyer.",
        "## Missing keys and services\n\n" + table(["What", "For", "Cost", "Who"], [["OpenAI key with credit", "All 20", "Paid by use", "Owner"], ["New Tavily key", "05 and 12 always. 01 and 02 optional", "1,000 credits a month are free", "Owner"], ["n8n", "Forms. The API works without it", "Free on your own computer with Docker", "Owner"], ["GitHub access", "To push this branch", "Free", "Owner"], ["Trello or Notion token", "15, optional", "Free", "Owner"], ["Review sites, accounting software, web shop and postage", "Extra functions of 09, 10 and 20", "Depends", "Later"]]),
        "## Actions for the owner, in this order\n\n1. Delete the old Tavily key and create a new one. See [SECURITY.md](SECURITY.md).\n2. Create an OpenAI key with a low monthly limit.\n3. Fill in `.env` and run the real tests. See [DEPLOYMENT.md](DEPLOYMENT.md).\n4. Push the `develop` branch and open a pull request.\n5. Choose one agent and show it to three possible customers."]) + "\n", encoding="utf-8")
    print("Docs written")


if __name__ == "__main__":
    main()
