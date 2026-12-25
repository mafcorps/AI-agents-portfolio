from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, norm, numbers, quote_in

RANK = {"Low": 0, "Medium": 1, "High": 2}


class PastCase(BaseModel):
    objection: str = Field(max_length=1000)
    response: str = Field(max_length=2000)
    outcome: Literal["won", "progressed", "lost", "unknown"]


class Input(AgentInput):
    objection: str = Field(min_length=3, max_length=2000)
    customer_name: str = Field("", max_length=200)
    product_service: str = Field(min_length=3, max_length=3000)
    customer_profile: str = Field("", max_length=3000)
    sales_stage: Literal["First contact", "Discovery", "Proposal sent", "Negotiation", "Closing"] = "Proposal sent"
    previous_conversation: str = Field("", max_length=10_000)
    sales_history: list[PastCase] = Field([], max_length=100)
    tone: Literal["Professional", "Friendly", "Confident", "Consultative"] = "Friendly"
    additional_context: str = Field("", max_length=3000)


class Strategy(BaseModel):
    name: str
    approach: str
    reply: str = Field(description="Exact words the salesperson can use, without placeholders")
    why: str
    when_to_use: str
    confidence: Literal["Low", "Medium", "High"]
    based_on_cases: list[int] = Field(description="Numbers of the past cases used, or empty")


class Output(BaseModel):
    likely_concern: str
    concern_evidence: str = Field(description="Quote from the conversation or objection that supports it")
    strategies: Annotated[list[Strategy], Field(min_length=3, max_length=3)]
    best: Literal[1, 2, 3]
    best_reason: str
    follow_up_question: str
    coach_tips: Annotated[list[str], Field(min_length=3, max_length=3)]


class ObjectionManager(Agent):
    id, name, tagline = "07", "Objection Manager", "Gives three honest answers to a sales objection"
    Input, Output = Input, Output
    instructions = """
You coach a salesperson through a customer objection.
- Give exactly three strategies that are really different, not the same idea in other words.
- Replies are short, natural and usable as they are. No pressure, no false urgency, no discounts unless the seller offered them.
- Each reply ends with one small next step the customer can easily accept.
- The follow-up question is for later in the talk. It must not repeat a question that is already in a reply.
- Use past cases only when they are supplied, and list their numbers. "progressed" is not a sale.
- Never invent results, savings, statistics or features."""

    def prepare(self, inp, ctx):
        wins = [n for n, c in enumerate(inp.sales_history, 1) if c.outcome in ("won", "progressed")]
        cap = "High" if len([c for c in inp.sales_history if c.outcome == "won"]) >= 3 else "Medium" if wins else "Low"
        hist = "\n".join(f"Case {n} ({c.outcome}): \"{c.objection}\" answered with \"{c.response}\"" for n, c in enumerate(inp.sales_history, 1))
        info = self.lines(objection=inp.objection, customer=inp.customer_name, product_or_service=inp.product_service, customer_profile=inp.customer_profile, sales_stage=inp.sales_stage, tone=inp.tone,
                          previous_conversation=inp.previous_conversation, additional_context=inp.additional_context)
        return Prepared({"highest_confidence_allowed": cap, "past_cases": len(inp.sales_history)}, f"{info}\n\nPAST CASES\n{hist or 'None'}")

    def check(self, inp, prep, out, ctx):
        cap = prep.facts["highest_confidence_allowed"]
        won = {n for n, c in enumerate(inp.sales_history, 1) if c.outcome in ("won", "progressed")}
        for s in out.strategies:
            s.based_on_cases = [n for n in s.based_on_cases if 1 <= n <= len(inp.sales_history)]
            limit = cap if set(s.based_on_cases) & won else "Low"
            if RANK[s.confidence] > RANK[limit]:
                s.confidence = limit
        if len({norm(s.reply) for s in out.strategies}) < 3:
            ctx.warn("Two strategies have the same reply.")
        if any(norm(out.follow_up_question) in norm(s.reply) for s in out.strategies):
            ctx.warn("The follow-up question repeats one of the replies.")
        extra = sorted(set(numbers(" ".join(s.reply for s in out.strategies))) - set(numbers(prep.content)))
        if extra:
            ctx.warn(f"Numbers that you did not supply appear in the replies: {', '.join(extra)}.")
            ctx.need_review("Unsupported numbers in the replies")
        if not quote_in(out.concern_evidence, prep.content, 3):
            out.concern_evidence = "No direct evidence. This is a hypothesis."
        return out

    def report(self, inp, prep, out):
        o = [f"# How to answer: \"{inp.objection}\"", f"**Likely concern:** {out.likely_concern}\n\n**Evidence:** {out.concern_evidence}"]
        if not inp.sales_history:
            o.append("No sales history was supplied, so every confidence level is Low.")
        for n, s in enumerate(out.strategies, 1):
            o.append(f"## {n}. {s.name}{' (recommended)' if n == out.best else ''}\n\n> {s.reply}\n\n- Approach: {s.approach}\n- Why: {s.why}\n- When: {s.when_to_use}\n- Confidence: {s.confidence}\n- Past cases used: {', '.join(map(str, s.based_on_cases)) or 'none'}")
        return "\n\n".join(o + [f"**Why number {out.best}:** {out.best_reason}", f"**Follow-up question:** {out.follow_up_question}", "## Tips\n\n" + bullets(out.coach_tips)])

    @classmethod
    def example(cls):
        return dict(objection="It's too expensive.", customer_name="Corner Cafe", product_service="One-page website, 300 euros", customer_profile="Small cafe without a website")

    @classmethod
    def sample_output(cls, system, user, schema):
        s = lambda n, r: dict(name=n, approach="Ask first", reply=r, why="It finds the real concern", when_to_use="Early", confidence="High", based_on_cases=[])
        return dict(likely_concern="Value, not price", concern_evidence="too expensive", strategies=[s("Clarify", "Fair enough. Is it the price itself, or whether it is worth it?"), s("Reduce", "Which part matters most to you? We could start there."), s("Compare", "What would you compare it with?")],
                    best=1, best_reason="It costs nothing to ask", follow_up_question="What would make it worth it?", coach_tips=["Listen", "Pause", "Ask one thing"])
