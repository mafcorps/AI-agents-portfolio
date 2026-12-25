import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, money, table


LEAK = re.compile(r"\b(the briefing|(was|were|is|are) not (requested|provided|supplied|specified|stated)|not a confirmed commitment|requested timeframe|the client (would|may|wants)|o briefing|n[aã]o (foi|foram) (indicad|fornecid|pedid)\w+|de briefing)\b", re.I)


class Input(AgentInput):
    client_name: str = Field("", max_length=200)
    client_briefing: str = Field(min_length=20, max_length=20_000)
    company_name: str = Field(min_length=2, max_length=200)
    company_description: str = Field(min_length=10, max_length=5000)
    product_service: str = Field(min_length=5, max_length=5000)
    price: str = Field("", max_length=300)
    currency: Literal["EUR", "USD", "GBP", "AED", "Other"] = "EUR"
    delivery_time: str = Field("", max_length=300)
    additional_requirements: str = Field("", max_length=5000)
    terms: str = Field("", max_length=5000)
    tone: Literal["Professional", "Corporate", "Persuasive", "Consultative"] = "Professional"


class Deliverable(BaseModel):
    item: str
    status: Literal["confirmed", "proposed"] = Field(description="confirmed only when the company said it offers exactly this")


class Internal(BaseModel):
    missing_information: list[str]
    risks: list[str]
    questions_for_client: Annotated[list[str], Field(min_length=3, max_length=3)]
    before_sending: list[str]


class Output(BaseModel):
    executive_summary: str
    client_needs: Annotated[list[str], Field(min_length=1, max_length=8)]
    solution: str
    scope: Annotated[list[str], Field(min_length=1, max_length=12)]
    out_of_scope: list[str]
    deliverables: Annotated[list[Deliverable], Field(min_length=1, max_length=15)]
    milestones: Annotated[list[str], Field(min_length=2, max_length=6)]
    next_steps: Annotated[list[str], Field(min_length=1, max_length=6)]
    internal: Internal


class ProposalCraft(Agent):
    id, name, tagline = "06", "ProposalCraft", "Turns a client briefing into a proposal without inventing prices or promises"
    Input, Output = Input, Output
    instructions = """
You write commercial proposals for small companies.
- Answer the needs in the briefing, one by one.
- A deliverable is "confirmed" only when the company description or product text says it. Anything else is "proposed".
- Do not write prices, discounts, payment terms, dates or guarantees. Price, delivery time and terms are added by the system, exactly as supplied.
- Never turn the date the client wants into a commitment.
- Advertising budgets and costs of third parties are not included unless the company says so. Put them out of scope.
- Everything outside "internal" is read by the client. Speak to them directly, with confidence and in plain words. Never mention the briefing, what was or was not supplied, missing information, or services they did not ask for.
- client_needs: only needs that this proposal answers. What we do not do goes in out_of_scope, in a friendly tone, with what the client can do instead when that is obvious. A date the client wants goes in next_steps as something to agree on together.
- Never offer what is out of scope under solution, scope or deliverables. milestones: at least two steps, without dates.
- Doubts, gaps and conflicts, such as a date we cannot promise, go only in "internal".
- "internal" is for the seller only: be frank about gaps and risks."""

    @staticmethod
    def price(inp) -> str:
        """The price exactly as supplied. The currency is added only to a bare number."""
        return f"{inp.price} {inp.currency}" if re.fullmatch(r"[\d.,' ]+", inp.price) and inp.currency != "Other" else inp.price

    def prepare(self, inp, ctx):
        tbc = "To be confirmed"
        facts = {"prepared_for": inp.client_name or tbc, "prepared_by": inp.company_name, "date": ctx.today.isoformat(), "price": self.price(inp) if inp.price else tbc,
                 "delivery_time": inp.delivery_time or tbc, "terms": inp.terms or "To be agreed"}
        info = self.lines(client=inp.client_name, our_company=inp.company_name, about_us=inp.company_description, what_we_offer=inp.product_service, price=inp.price, currency=inp.currency,
                          delivery_time=inp.delivery_time, additional_requirements=inp.additional_requirements, terms=inp.terms, tone=inp.tone)
        return Prepared(facts, f"{info}\n\nCLIENT BRIEFING\n{inp.client_briefing}")

    def check(self, inp, prep, out, ctx):
        client_text = out.model_dump_json(exclude={"internal"})
        extra = money(client_text) - money(prep.content) - money(f"{inp.currency} {inp.price}")
        if extra:
            ctx.warn("Amounts that you did not supply appear in the text: " + ", ".join(str(e) for e in sorted(extra)) + ".")
            ctx.need_review("Unsupported amounts in the proposal")
        if LEAK.search(client_text):
            ctx.warn("The client part talks about the briefing or about missing information. Rewrite that sentence before sending.")
            ctx.need_review("Internal remarks in the part for the client")
        for word in ("guarantee", "garantimos", "garantia", "garantizamos"):
            if word in client_text.lower() and word not in prep.content.lower():
                ctx.warn("The text mentions a guarantee that you did not supply.")
                ctx.need_review("Unsupported guarantee in the proposal")
                break
        if not inp.price:
            ctx.need_review("The price is still to be confirmed")
        return out

    def client_document(self, inp, prep, out) -> str:
        f = prep.facts
        return "\n\n".join([f"# Commercial proposal\n\n- Prepared for: {f['prepared_for']}\n- Prepared by: {f['prepared_by']}\n- Date: {f['date']}", f"## Summary\n\n{out.executive_summary}", "## Your needs\n\n" + bullets(out.client_needs),
                            f"## Our solution\n\n{out.solution}", "## Scope\n\n" + bullets(out.scope), "## Not included\n\n" + bullets(out.out_of_scope),
                            "## Deliverables\n\n" + table(["Deliverable", "Status"], [[d.item, "Confirmed" if d.status == "confirmed" else "Proposed, subject to confirmation"] for d in out.deliverables]),
                            f"## Timeline\n\nDelivery time: {f['delivery_time']}\n\n{bullets(out.milestones)}", f"## Investment\n\n{f['price']}", f"## Terms\n\n{f['terms']}", "## Next steps\n\n" + bullets(out.next_steps)])

    def report(self, inp, prep, out):
        prep_doc = self.client_document(inp, prep, out)
        i = out.internal
        return prep_doc + "\n\n---\n\n# Internal notes: do not send\n\n## Missing information\n\n" + bullets(i.missing_information) + "\n\n## Risks\n\n" + bullets(i.risks) + "\n\n## Ask the client\n\n" + bullets(i.questions_for_client) + "\n\n## Before sending\n\n" + bullets(i.before_sending)

    @classmethod
    def example(cls):
        return dict(client_name="Corner Cafe", client_briefing="Hello, we need a simple website with our menu and opening hours. We would like it before February.", company_name="Storefront Studio", company_description="We build one-page websites for local shops.",
                    product_service="One-page website and Google profile setup", price="300", currency="EUR", delivery_time="5 working days after receiving the content")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(executive_summary="A one-page website with menu and hours.", client_needs=["Show the menu", "Show opening hours"], solution="One page that works on a phone.", scope=["Design", "Build"], out_of_scope=["Advertising budget"],
                    deliverables=[dict(item="One-page website", status="confirmed"), dict(item="Photo session", status="proposed")], milestones=["Preview", "Launch"], next_steps=["Confirm the content"],
                    internal=dict(missing_information=["Domain name"], risks=["February is a wish, not a commitment"], questions_for_client=["Do you have a domain?", "Who writes the menu?", "Do you have photos?"], before_sending=["Check the price"]))
