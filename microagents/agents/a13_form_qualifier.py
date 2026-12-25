import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import EMAIL, URL, bullets, money, quote_in, table, words


class Weights(BaseModel):
    budget: int = Field(30, ge=0, le=100)
    timeline: int = Field(25, ge=0, le=100)
    role: int = Field(20, ge=0, le=100)
    fit: int = Field(25, ge=0, le=100)
    hot_from: int = Field(75, ge=1, le=100)
    warm_from: int = Field(50, ge=1, le=100)

    @model_validator(mode="after")
    def _sum(self):
        if self.budget + self.timeline + self.role + self.fit != 100:
            raise ValueError("the four weights must add up to 100")
        if self.warm_from >= self.hot_from:
            raise ValueError("warm_from must be lower than hot_from")
        return self


SHARE = {"budget": {"above_minimum": 1, "around_minimum": .67, "below_minimum": .17, "unknown": .33}, "timeline": {"within_1_month": 1, "1_to_3_months": .72, "later": .32, "unknown": .2},
         "role": {"decision_maker": 1, "influencer": .6, "researcher": .25, "unknown": .25}, "fit": {"strong": 1, "partial": .52, "weak": 0, "unknown": .24}}


class Input(AgentInput):
    contact_name: str = Field("", max_length=200)
    contact_email: str = Field("", max_length=200)
    company: str = Field("", max_length=200)
    message: str = Field(min_length=2, max_length=10_000)
    what_you_sell: str = Field(min_length=5, max_length=3000)
    ideal_customer: str = Field("", max_length=2000)
    budget: Literal["above_minimum", "around_minimum", "below_minimum", "unknown"] = "unknown"
    timeline: Literal["within_1_month", "1_to_3_months", "later", "unknown"] = "unknown"
    role: Literal["decision_maker", "influencer", "researcher", "unknown"] = "unknown"
    fit: Literal["strong", "partial", "weak", "unknown"] = "unknown"
    weights: Weights = Weights()


class Reading(BaseModel):
    criterion: Literal["timeline", "role", "fit"]
    value: str = Field(description="One of the allowed values")
    quote: str = Field(description="Words from the message that show it")


class Contradiction(BaseModel):
    criterion: Literal["budget", "timeline", "role", "fit"]
    quote: str = Field(description="Words from the message that contradict the answer")
    explanation: str


class Output(BaseModel):
    need: str
    readings: list[Reading] = Field(description="Only for criteria marked unknown, and only when the message really shows it")
    contradictions: list[Contradiction] = Field(description="Only when an answer that is not unknown says something else than the message")
    questions: Annotated[list[str], Field(max_length=3)]
    first_reply: str


class FormQualifier(Agent):
    id, name, tagline = "13", "Form Qualifier", "Scores each new enquiry with the same rules and drafts the reply"
    Input, Output = Input, Output
    instructions = """
You help a small team answer new enquiries.
- Criteria marked unknown can be read from the message only with a quote. timeline: within_1_month, 1_to_3_months or later. role: decision_maker, influencer or researcher. fit: strong, partial or weak.
- Never guess the budget. Do not calculate scores: the system does it.
- Do not judge a person by name, spelling, language or nationality.
- A contradiction is an answer that says one thing while the message says another. An answer marked unknown is never a contradiction.
- Check every answer against the message, one by one: budget, timeline, role and fit.
- Up to 3 questions, for what is still unknown.
- First reply: at most 100 words, specific and friendly, no prices or promises that were not supplied. Do not repeat private things, such as who in the family decides about money, and do not mention contradictions. End with one easy question about the job itself."""

    def prepare(self, inp, ctx):
        spam = [w for w, bad in (("many links", len(URL.findall(inp.message)) > 2), ("typical spam words", bool(re.search(r"\b(crypto investment|backlinks?|guest post|casino|viagra|seo ranking first page)\b", inp.message, re.I))),
                                 ("invalid email", bool(inp.contact_email) and not EMAIL.fullmatch(inp.contact_email))) if bad]
        if len(spam) >= 2:
            ctx.need_review("This looks like spam")
        answers = {k: getattr(inp, k) for k in SHARE}
        info = self.lines(contact=inp.contact_name, company=inp.company, we_sell=inp.what_you_sell, ideal_customer=inp.ideal_customer, **answers)
        return Prepared({"answers": answers, "answers_given": dict(answers), "spam_signs": spam}, f"{info}\n\nMESSAGE\n{inp.message}")

    @staticmethod
    def score(answers: dict, w: Weights) -> dict:
        parts = {k: round(getattr(w, k) * SHARE[k][answers[k]]) for k in SHARE}
        total = sum(parts.values())
        return {"score": total, "tier": "Hot" if total >= w.hot_from else "Warm" if total >= w.warm_from else "Cold", "points": {k: f"{v} of {getattr(w, k)}" for k, v in parts.items()}}

    def check(self, inp, prep, out, ctx):
        ans, used = dict(prep.facts["answers"]), []
        for r in out.readings:
            if ans[r.criterion] == "unknown" and r.value in SHARE[r.criterion] and r.value != "unknown" and quote_in(r.quote, inp.message, 4):
                ans[r.criterion] = r.value
                used.append(r)
                ctx.cite(r.quote, "Message")
        out.readings = used
        before = self.score(prep.facts["answers"], inp.weights)
        prep.facts.update(answers=ans, **self.score(ans, inp.weights))
        if used and before["tier"] != prep.facts["tier"]:
            ctx.warn(f"The message changed the tier from {before['tier']} to {prep.facts['tier']}.")
        prep.facts["still_unknown"] = [k for k, v in ans.items() if v == "unknown"]
        prep.facts["next_step"] = {"Hot": "Contact today", "Warm": "Contact this week", "Cold": "Send a polite reply"}[prep.facts["tier"]]
        given = prep.facts["answers_given"]
        out.contradictions = [c for c in out.contradictions if given[c.criterion] != "unknown" and quote_in(c.quote, inp.message, 4)]
        if out.contradictions:
            ctx.need_review("The answers and the message do not match")
        if words(out.first_reply) > 110:
            ctx.warn("The first reply is longer than 100 words.")
        extra = money(out.first_reply) - money(prep.content)
        if extra:
            ctx.warn("The first reply mentions a price that you did not supply.")
            ctx.need_review("Unsupported price in the reply")
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        return "\n\n".join([f"# {f['tier']}: {f['score']} out of 100", f"**Next step:** {f['next_step']}.", f"**Need:** {out.need}", table(["Criterion", "Answer", "Points"], [[k.capitalize(), f["answers"][k].replace("_", " "), f["points"][k]] for k in SHARE]),
                            "## Read from the message\n\n" + bullets(f"{r.criterion}: {r.value.replace('_', ' ')} (\"{r.quote}\")" for r in out.readings) if out.readings else "Nothing was added from the message.",
                            "## Contradictions\n\n" + bullets(f"{c.criterion.capitalize()}: {c.explanation} (\"{c.quote}\")" for c in out.contradictions), "## Questions\n\n" + bullets(out.questions), f"## First reply\n\n{out.first_reply}"] + ([f"Possible spam: {', '.join(f['spam_signs'])}."] if f["spam_signs"] else []))

    @classmethod
    def example(cls):
        return dict(contact_name="Ana", contact_email="ana@example.com", company="Corner Cafe", message="I own a cafe and we need a website before the end of the month.", what_you_sell="Websites for local shops", budget="around_minimum", fit="strong")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(need="A website this month.", readings=[dict(criterion="timeline", value="within_1_month", quote="before the end of the month"), dict(criterion="role", value="decision_maker", quote="I own a cafe")], contradictions=[], questions=["Do you have photos?"], first_reply="Hi Ana, thank you for writing. Do you have photos of the cafe?")
