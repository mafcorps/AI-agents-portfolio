import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.errors import AgentError
from ..core.text import bullets, norm, quote_in, table, words

DOUBT = re.compile(r"\b(search results?|(could ?n.t|unable to|not able to|wasn.t able to) (verify|confirm)|same organi[sz]ation)\b", re.I)


class Input(AgentInput):
    contact_name: str = Field("", max_length=200)
    contact_role: str = Field("", max_length=200)
    company_name: str = Field(min_length=2, max_length=200)
    company_website: str = Field("", max_length=500)
    location: str = Field("", max_length=200)
    product_service: str = Field(min_length=5, max_length=2000)
    ideal_customer: str = Field("", max_length=1000)
    value_proposition: str = Field(min_length=5, max_length=1000)
    tone: Literal["Professional", "Friendly", "Direct", "Consultative"] = "Friendly"
    call_to_action: str = Field(min_length=3, max_length=300)


class Fact(BaseModel):
    fact: str
    quote: str = Field(description="Copied word for word from a search result")
    url: str


class PainPoint(BaseModel):
    pain_point: str
    quote: str = Field(description="Copied from a search result, or empty when this is only a hypothesis")
    url: str
    business_impact: str
    how_we_help: str


class Output(BaseModel):
    same_company: Literal["yes", "unsure", "no"] = Field(description="Are the results about the right company?")
    summary: str
    facts: list[Fact]
    pain_points: Annotated[list[PainPoint], Field(max_length=3)]
    connection_request: str
    first_message: str
    follow_up: str
    verify_first: list[str]


class LeadDetective(Agent):
    id, name, tagline = "05", "Lead Detective", "Researches a company with sources and writes the first contact"
    needs = ("ai", "search")
    Input, Output = Input, Output
    instructions = """
You research a company before a first sales contact.
- Facts need a word-for-word quote and the link of the search result it came from.
- A pain point with a quote is supported. Without a quote it is a hypothesis: leave quote and url empty. Having none is a valid answer.
- Never say you saw a LinkedIn profile. Never write about the private life of a person.
- Connection request: at most 300 characters and no sales pitch. First message: at most 120 words, starts from a real fact and ends with the call to action exactly as written. Follow-up: at most 80 words, no pressure.
- The first message sounds like one person writing to another. Never "X says that" and no description of the source.
- If the results may be about another company, answer "unsure" or "no" and leave facts and pain_points empty. Do not describe other companies as if they were this one.
- The messages are read by the contact. Never mention searching, results, verifying or doubt about who they are. Without a real fact, say in one sentence what we sell and why it can help their kind of company."""

    def prepare(self, inp, ctx):
        place = f" {inp.location}" if inp.location else ""
        found = {}
        for q in (f"\"{inp.company_name}\"{place} company products services customers", f"\"{inp.company_name}\"{place} news expansion hiring challenges"):
            for r in ctx.search(q, max_results=6):
                found.setdefault(r["url"], r)
        if not found:
            raise AgentError("NO_RESULTS", "The search found nothing about this company. Check the name or add the location.")
        res = list(found.values())[:10]
        info = self.lines(contact=inp.contact_name, role=inp.contact_role, company=inp.company_name, website=inp.company_website, location=inp.location, we_sell=inp.product_service, ideal_customer=inp.ideal_customer,
                          value_proposition=inp.value_proposition, tone=inp.tone, call_to_action=inp.call_to_action)
        text = "\n\n".join(f"RESULT {r['url']}\n{r['title']} ({r['date'] or 'no date'})\n{r['content'][:1500]}" for r in res)
        return Prepared({"sources": [{"title": r["title"], "url": r["url"], "date": r["date"]} for r in res], "_by_url": {r["url"]: r["title"] + " " + r["content"] for r in res}}, f"{info}\n\nSEARCH RESULTS\n{text}")

    def check(self, inp, prep, out, ctx):
        by = prep.facts.pop("_by_url")
        real = lambda q, u: u in by and quote_in(q, by[u])
        kept = [f for f in out.facts if real(f.quote, f.url)]
        if out.same_company != "yes":
            if out.facts or out.pain_points:
                ctx.warn("Facts were left out, because they may be about another company.")
            out.facts, out.pain_points, kept = [], [], []
        if len(kept) < len(out.facts):
            ctx.warn(f"{len(out.facts) - len(kept)} fact(s) without a real source were removed.")
        out.facts = kept
        for f in kept:
            ctx.cite(f.quote, f.url)
        status = []
        for p in out.pain_points:
            ok = bool(p.quote) and real(p.quote, p.url)
            if ok:
                ctx.cite(p.quote, p.url)
            else:
                p.quote = p.url = ""
            status.append("supported" if ok else "hypothesis")
        prep.facts["pain_point_status"] = status
        for label, text, n, unit in (("connection request", out.connection_request, 300, "characters"), ("first message", out.first_message, 120, "words"), ("follow-up", out.follow_up, 80, "words")):
            size = len(text) if unit == "characters" else words(text)
            if size > n:
                ctx.warn(f"The {label} has {size} {unit}. The limit is {n}.")
        if DOUBT.search(" ".join((out.connection_request, out.first_message, out.follow_up))):
            ctx.need_review("A message talks about our research. Rewrite that sentence before sending")
        if norm(inp.call_to_action) not in norm(out.first_message):
            ctx.warn("The first message does not contain the exact call to action.")
        if out.same_company != "yes":
            ctx.need_review("The results may be about another company with the same name")
        if not kept:
            ctx.need_review("No fact about the company could be verified")
        return out

    def report(self, inp, prep, out):
        used = {f.url for f in out.facts} | {p.url for p in out.pain_points if p.url}
        rows = [[p.pain_point, s, p.quote, p.url, p.how_we_help] for p, s in zip(out.pain_points, prep.facts["pain_point_status"])]
        return "\n\n".join([f"# Lead report: {inp.company_name}", out.summary, "## Verified facts\n\n" + table(["Fact", "Quote", "Source"], [[f.fact, f.quote, f.url] for f in out.facts]),
                            "## Possible needs\n\n" + table(["Need", "Status", "Quote", "Source", "How you help"], rows), f"## Connection request\n\n{out.connection_request}", f"## First message\n\n{out.first_message}",
                            f"## Follow-up\n\n{out.follow_up}", "## Verify before contact\n\n" + bullets(out.verify_first), "## Sources\n\n" + (bullets(f"[{s['title']}]({s['url']})" for s in prep.facts["sources"] if s["url"] in used) if used else f"{len(prep.facts['sources'])} pages were read and none could be confirmed as this company, so none is used.")])

    sample_results = [{"title": "Tulp Dental grows", "url": "https://example.com/tulp", "date": "2026-12-10", "content": "Tulp Dental will open two clinics in The Hague. Patients say it is hard to reach the clinic by phone."}]

    @classmethod
    def example(cls):
        return dict(contact_name="Sam", contact_role="Practice manager", company_name="Tulp Dental", location="The Hague", product_service="AI receptionist for clinics", value_proposition="Answers calls after hours", call_to_action="Shall I send a two-minute demo?")

    @classmethod
    def sample_output(cls, system, user, schema):
        u = "https://example.com/tulp"
        return dict(same_company="yes", summary="A dental group in The Hague.", facts=[dict(fact="Two new clinics", quote="Tulp Dental will open two clinics in The Hague", url=u), dict(fact="Invented", quote="It won an award last year", url=u)],
                    pain_points=[dict(pain_point="Hard to reach", quote="Patients say it is hard to reach the clinic by phone", url=u, business_impact="Missed patients", how_we_help="Answers calls"), dict(pain_point="Old software", quote="", url="", business_impact="Time", how_we_help="Less typing")],
                    connection_request="Hi Sam, I read about the two new clinics in The Hague.", first_message="Hi Sam, congratulations on the new clinics. Shall I send a two-minute demo?", follow_up="Hi Sam, just checking in once.", verify_first=["Opening dates"])
