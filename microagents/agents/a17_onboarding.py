from datetime import date, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.retrieval import best_passages
from ..core.text import bullets, table, words
from .a16_contract_auditor import locate


def workdays(start: date, n: int = 5) -> list[date]:
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d += timedelta(1)
    return out


class Input(AgentInput):
    handbook: FileInput
    mode: Literal["plan", "question"] = "plan"
    first_name: str = Field("", max_length=100)
    role: str = Field(min_length=2, max_length=200)
    start_date: date | None = None
    manager: str = Field("your manager", max_length=200)
    experience: Literal["Junior", "Mid-level", "Senior"] = "Mid-level"
    question: str = Field("", max_length=2000, description="Needed in question mode")
    conversation: list[Annotated[str, Field(max_length=3000)]] = Field([], max_length=20, description="Earlier messages, oldest first")


class Step(BaseModel):
    day: Annotated[int, Field(ge=1, le=5)]
    activity: str
    with_whom: str = Field(description="A person or role named in the input, such as the manager. Empty when unknown")
    quote: str = Field(description="Handbook sentence this is based on, or empty for your own suggestion")


class Rule(BaseModel):
    rule: str
    quote: str


class PlanOut(BaseModel):
    welcome_message: str
    steps: Annotated[list[Step], Field(min_length=5, max_length=20)]
    rules: list[Rule]
    tools: list[Rule]
    manager_checklist: Annotated[list[str], Field(min_length=2, max_length=10)]


class AnswerOut(BaseModel):
    found: bool
    answer: str
    quotes: list[str]


class Onboarding(Agent):
    id, name, tagline = "17", "Onboarding Guide", "Plans the first week from your handbook and answers questions with the source"
    Input, Output = Input, PlanOut
    instructions = """
You prepare the first week of a new colleague from the company handbook.
- Rules, tools, people and benefits come only from the handbook, with a word-for-word quote.
- An activity without a quote is your own suggestion. That is allowed, but leave the quote empty.
- Cover days 1 to 5 with at least one step each. Fit the role and the experience.
- When something in the handbook happens on one of the working days listed, such as "the first Monday of the month", put it on that day. Respect what the handbook says about the first day.
- Tools are programs and equipment the person works with, not safety equipment.
- Make each activity concrete: what the person does, and what they can do alone at the end. Do not repeat an activity.
- Welcome message: at most 100 words, warm, without promises.
- Never invent a policy, a person, a password or a benefit."""
    QA = """
You answer a question of a new colleague using only the handbook passages.
- Answer with at least one word-for-word quote. If the passages do not answer it, set found to false and leave the answer empty.
- Do not add general knowledge, even when you are sure.
- For health, safety, contracts, pay or complaints, repeat the rule and refer the person to the manager."""

    def prepare(self, inp, ctx):
        pages = inp.handbook.pages()
        if inp.mode == "question":
            if len(inp.question) < 3:
                raise AgentError("INVALID_INPUT", "Write a question.")
            hits = best_passages(" ".join(inp.conversation[-4:] + [inp.question] * 2), [("Handbook", n, p) for n, p in enumerate(pages, 1)], 6)
            talk = "\n".join(inp.conversation[-10:]) or "None"
            body = "\n\n".join(f"PAGE {h['page']}\n{h['text']}" for h in hits)
            return Prepared({"mode": "question", "answer": f"This is not in the handbook. Please ask {inp.manager}.", "found": False, "sources": [], "_pages": pages}, f"Role: {inp.role}\n\nEARLIER MESSAGES\n{talk}\n\nQUESTION\n{inp.question}\n\nHANDBOOK PASSAGES\n{body}", skip_ai=not hits)
        if not inp.start_date or not inp.first_name:
            raise AgentError("INVALID_INPUT", "A plan needs first_name and start_date.")
        days = workdays(inp.start_date)
        if days[0] != inp.start_date:
            ctx.warn("The start date is in a weekend, so the plan starts on the next Monday.")
        text = "\n\n".join(f"PAGE {n}\n{p}" for n, p in enumerate(pages, 1))
        if len(text) > 200_000:
            text = text[:200_000]
            ctx.warn("The handbook is very long. Only the first part was used for the plan.")
        info = self.lines(name=inp.first_name, role=inp.role, experience=inp.experience, manager=inp.manager, working_days=", ".join(f"day {i} is {d.isoformat()}" for i, d in enumerate(days, 1)))
        ctx.warn("The plan does not know public holidays.")
        return Prepared({"mode": "plan", "dates": [d.isoformat() for d in days], "_pages": pages}, f"{info}\n\nHANDBOOK\n{text}")

    def generate(self, inp, prep, ctx):
        q = inp.mode == "question"
        return ctx.ask(self.system(inp, ctx, self.QA if q else None), f"<input>\n{self.fence(prep.content)}\n</input>", AnswerOut if q else PlanOut)

    def check(self, inp, prep, out, ctx):
        pages = prep.facts["_pages"]
        if inp.mode == "question":
            src = [(q, locate(q, pages)) for q in out.quotes]
            src = [(q, p) for q, p in src if p]
            if out.found and src:
                prep.facts.update(answer=out.answer, found=True, sources=[{"quote": q, "page": p} for q, p in src])
                for q, p in src:
                    ctx.cite(q, f"Handbook, page {p}")
            elif out.found:
                ctx.warn("The answer had no real quote from the handbook, so it was not used.")
            return None
        gone = 0
        for k in ("rules", "tools"):
            good = [(r, locate(r.quote, pages)) for r in getattr(out, k)]
            gone += sum(p is None for _, p in good)
            setattr(out, k, [r for r, p in good if p])
            prep.facts[f"{k}_pages"] = [p for _, p in good if p]
        if gone:
            ctx.warn(f"{gone} rule(s) or tool(s) without a real quote were removed.")
        rows = []
        for s in sorted(out.steps, key=lambda s: s.day):
            pg = locate(s.quote, pages) if s.quote else None
            if s.quote and not pg:
                s.quote = ""
            rows.append({"day": s.day, "date": prep.facts["dates"][s.day - 1], "activity": s.activity, "with": s.with_whom, "source": f"Handbook, page {pg}" if pg else "Suggestion"})
            if pg:
                ctx.cite(s.quote, f"Handbook, page {pg}")
        prep.facts["plan"] = rows
        if {r["day"] for r in rows} != {1, 2, 3, 4, 5}:
            ctx.warn("Some days have no activity.")
        if words(out.welcome_message) > 120:
            ctx.warn("The welcome message is longer than 100 words.")
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        if f["mode"] == "question":
            return f"# {inp.question}\n\n{f['answer']}" + ("\n\n## Source\n\n" + bullets(f"Page {s['page']}: \"{s['quote']}\"" for s in f["sources"]) if f["sources"] else "")
        return "\n\n".join([f"# First week of {inp.first_name}", out.welcome_message, "## Plan\n\n" + table(["Day", "Date", "Activity", "With", "Source"], [[r["day"], r["date"], r["activity"], r["with"], r["source"]] for r in f["plan"]]),
                            "## Rules to know\n\n" + table(["Rule", "Page", "Exact words"], [[r.rule, p, r.quote] for r, p in zip(out.rules, f["rules_pages"])]), "## Tools\n\n" + table(["Tool", "Page", "Exact words"], [[r.rule, p, r.quote] for r, p in zip(out.tools, f["tools_pages"])]),
                            f"## For {inp.manager}\n\n" + bullets(out.manager_checklist)])

    HANDBOOK = "Team handbook. Opening hours are from 8:00 to 18:00. Every barista completes the hygiene training in the first week. We use the Planny app for shifts. Report sickness by phone before 7:00. Holidays need approval from the manager two weeks before."

    @classmethod
    def example(cls):
        import base64
        return dict(handbook=dict(filename="handbook.txt", content_base64=base64.b64encode(cls.HANDBOOK.encode()).decode()), first_name="Ana", role="Barista", start_date="2027-01-09", manager="Rui")

    @classmethod
    def sample_output(cls, system, user, schema):
        if schema is AnswerOut:
            q = "Report sickness by phone before 7:00"
            return dict(found=q in user, answer="Call before 7:00." if q in user else "", quotes=[q] if q in user else [])
        return dict(welcome_message="Welcome Ana!", steps=[dict(day=i, activity="Hygiene training" if i == 1 else "Work with a colleague", with_whom="Rui", quote="Every barista completes the hygiene training in the first week" if i == 1 else "") for i in range(1, 6)],
                    rules=[dict(rule="Call when sick", quote="Report sickness by phone before 7:00"), dict(rule="Free lunch", quote="Lunch is free for everybody here")], tools=[dict(rule="Planny", quote="We use the Planny app for shifts")], manager_checklist=["Prepare the uniform", "Create the Planny account"])
