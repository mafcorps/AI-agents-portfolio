import hashlib
from datetime import timedelta
from typing import Annotated, Literal
from urllib.parse import urlsplit

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, norm, quote_in, table, words
from .a09_debt_collector import read_date

# Points for what happened. Growth on its own never reaches "High".
POINTS = {"asks_for_supplier": 70, "replaces_supplier": 55, "announces_project": 45, "states_problem": 40, "hires_for_this_need": 30, "new_rule_or_deadline": 25,
          "new_location": 12, "funding": 10, "leadership_change": 8, "general_growth": 5}
DIRECT = {"asks_for_supplier", "replaces_supplier", "announces_project", "states_problem"}
LABEL = {"asks_for_supplier": "Asks for a supplier", "replaces_supplier": "Replaces a supplier", "announces_project": "Announces a related project", "states_problem": "States the problem", "hires_for_this_need": "Hires for this need",
         "new_rule_or_deadline": "New rule or deadline", "new_location": "New location", "funding": "Funding", "leadership_change": "New manager", "general_growth": "General growth"}


class Input(AgentInput):
    target: str = Field(min_length=2, max_length=300, description="A company, or a type of company")
    location: str = Field("", max_length=200)
    product_service: str = Field(min_length=5, max_length=2000)
    problem_solved: str = Field(min_length=5, max_length=1000, description="The problem your product solves, in the words of a customer")
    period: Literal["week", "month", "year"] = "month"
    known_signal_ids: list[str] = Field([], max_length=2000, description="Signals already seen, so that a scheduled run shows only new ones")


class Signal(BaseModel):
    company: str
    kind: Literal["asks_for_supplier", "replaces_supplier", "announces_project", "states_problem", "hires_for_this_need", "new_rule_or_deadline", "new_location", "funding", "leadership_change", "general_growth"]
    what_happened: str
    quote: str = Field(description="Copied word for word from the result")
    url: str
    link_to_product: str
    relevance: Annotated[int, Field(ge=0, le=3)] = Field(description="0 unrelated, 1 weak, 2 clear, 3 exactly this problem")
    contact_role: str = Field(description="Job title, never a person's name")


class Output(BaseModel):
    signals: Annotated[list[Signal], Field(max_length=15)]
    first_message: str = Field(description="Under 80 words, for the best signal. Empty when there is none")
    ambiguities: list[str]


class BuyingSignals(Agent):
    id, name, tagline = "12", "Buying Signal Hunter", "Finds public signs that a company needs what you sell, with proof"
    needs = ("ai", "search")
    Input, Output = Input, Output
    instructions = """
You look for signs that a company needs a specific product now.
- Growth, funding, awards or a new office are not buying intent by themselves. Label them as funding, new_location or general_growth.
- asks_for_supplier: a tender, a request for proposals or "looking for a supplier". replaces_supplier: leaves or changes a supplier. announces_project: a project that needs this kind of product. states_problem: the company or its customers describe the problem. hires_for_this_need: a vacancy whose tasks are this problem.
- When in doubt choose the weaker label. An empty list is a good answer.
- Each signal needs a word-for-word quote and the link of the same result.
- Relevance is about this product only.
- Use job titles, never names of people.
- The message mentions the event naturally and asks one question. No pressure and no claim to know their plans."""

    def prepare(self, inp, ctx):
        place = f" {inp.location}" if inp.location else ""
        found: dict = {}
        for q, kw in ((f"{inp.target}{place} {inp.problem_solved}"[:380], {}), (f"{inp.target}{place} tender OR \"request for proposal\" OR \"looking for\" {inp.product_service}"[:380], {}),
                      (f"{inp.target}{place} news announces hiring project"[:380], {"topic": "news"})):
            for r in ctx.search(q, time_range=inp.period, max_results=8, **kw):
                found.setdefault(r["url"], r)
        res = list(found.values())[:18]
        info = self.lines(target=inp.target, location=inp.location, we_sell=inp.product_service, problem_we_solve=inp.problem_solved, period=f"from {(ctx.today - timedelta({'week': 7, 'month': 31, 'year': 366}[inp.period])).isoformat()} to {ctx.today.isoformat()}")
        text = "\n\n".join(f"RESULT {r['url']}\n{r['title']} ({r['date'] or 'no date'})\n{r['content'][:1500]}" for r in res)
        if not res:
            ctx.warn("The search found nothing in this period.")
        return Prepared({"results_read": len(res), "scored_signals": [], "verdict": "No signal found", "_by": {r["url"]: r for r in res}}, f"{info}\n\nSEARCH RESULTS\n{text}", skip_ai=not res)

    @staticmethod
    def signal_id(s: Signal) -> str:
        return hashlib.sha256(f"{norm(s.company)}|{s.kind}|{norm(s.quote)[:120]}".encode()).hexdigest()[:16]

    def check(self, inp, prep, out, ctx):
        by = prep.facts["_by"]
        rows, dropped, known = [], 0, 0
        for s in out.signals:
            r = by.get(s.url)
            if not r or not quote_in(s.quote, f"{r['title']} {r['content']}") or s.relevance == 0:
                dropped += 1
                continue
            sid = self.signal_id(s)
            if sid in inp.known_signal_ids or sid in {x["id"] for x in rows}:
                known += 1
                continue
            when = read_date(r["date"][:10])
            age = (ctx.today - when).days if when else None
            fresh = 0.7 if age is None else 1.0 if age <= 31 else 0.8 if age <= 92 else 0.5
            domains = {urlsplit(x.url).hostname for x in out.signals if norm(x.company) == norm(s.company) and x.url in by and quote_in(x.quote, f"{by[x.url]['title']} {by[x.url]['content']}")}
            score = min(100, round(POINTS[s.kind] * {1: 0.5, 2: 0.9, 3: 1.2}[s.relevance] * fresh) + (8 if len(domains) > 1 else 0))
            level = "High" if score >= 50 and s.kind in DIRECT else "Medium" if score >= 25 else "Low"
            rows.append({"id": sid, "company": s.company, "kind": LABEL[s.kind], "what_happened": s.what_happened, "quote": s.quote, "url": s.url, "date": r["date"] or "No date", "intent": level, "score": score,
                         "direct_intent": s.kind in DIRECT, "independent_sources": len(domains), "why": s.link_to_product, "contact_role": s.contact_role})
            ctx.cite(s.quote, s.url)
        rows.sort(key=lambda x: -x["score"])
        if dropped:
            ctx.warn(f"{dropped} signal(s) without a real quote or link to the product were removed.")
        if known:
            ctx.warn(f"{known} signal(s) were already known.")
        prep.facts["scored_signals"] = rows
        best = rows[0]["intent"] if rows else None
        prep.facts["verdict"] = {"High": "Direct buying intent found", "Medium": "Possible need, not confirmed", "Low": "Only general news, no buying intent"}.get(best, "No signal found")
        if best in (None, "Low"):
            out.first_message = ""
        elif words(out.first_message) > 80:
            ctx.warn("The first message has more than 80 words.")
        out.signals = []
        return out

    def report(self, inp, prep, out):
        prep.facts.pop("_by", None)
        rows = prep.facts["scored_signals"]
        o = [f"# Buying signals: {inp.target}", f"**{prep.facts['verdict']}.** {prep.facts['results_read']} results were read.", "## Signals\n\n" + table(["Company", "What", "Date", "Intent", "Score", "Quote", "Source"], [[r["company"], r["kind"], r["date"], r["intent"], r["score"], r["quote"], r["url"]] for r in rows])]
        if out and out.first_message:
            o.append(f"## First message\n\nTo: {rows[0]['contact_role']} at {rows[0]['company']}\n\n{out.first_message}")
        return "\n\n".join(o + ["## To check\n\n" + bullets(out.ambiguities if out else []), "A signal is a reason to ask, not proof that a company will buy."])

    sample_results = [{"title": "Tulp Dental looks for a phone solution", "url": "https://example.com/a", "date": "2026-12-15", "content": "Tulp Dental is looking for a supplier to answer patient calls after hours."}, {"title": "Noord Clinics raises 5 million", "url": "https://example.org/b", "date": "2026-12-01", "content": "Noord Clinics raised 5 million euros to grow in Rotterdam."}]

    @classmethod
    def example(cls):
        return dict(target="dental clinics", location="The Hague", product_service="AI receptionist that answers calls", problem_solved="patients cannot reach the clinic by phone")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(signals=[dict(company="Tulp Dental", kind="asks_for_supplier", what_happened="Wants a supplier for calls", quote="Tulp Dental is looking for a supplier to answer patient calls after hours", url="https://example.com/a", link_to_product="Same problem", relevance=3, contact_role="Practice manager"),
                             dict(company="Noord Clinics", kind="funding", what_happened="Raised money", quote="Noord Clinics raised 5 million euros", url="https://example.org/b", link_to_product="May grow", relevance=1, contact_role="Operations manager"),
                             dict(company="Ghost", kind="asks_for_supplier", what_happened="Invented", quote="Ghost needs you today", url="https://example.com/a", link_to_product="x", relevance=3, contact_role="x")],
                    first_message="Hello, I read that you are looking for help with calls after hours. Is that still open?", ambiguities=[])
