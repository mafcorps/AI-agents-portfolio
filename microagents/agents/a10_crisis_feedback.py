import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import EMAIL, URL, bullets, norm, quote_in

SERIOUS = re.compile(r"\b(food poisoning|poison\w*|hospital|ambulance|injur\w+|burn(?:ed|t)|allerg\w+|assault\w*|harass\w+|racis\w+|discriminat\w+|sexist|theft|stole\w*|fraud\w*|scam\w*|lawyer|sue|lawsuit|police|"
                     r"intoxica\w+|vomit\w*|ferid\w+|queim\w+|alergi\w+|ass[eé]di\w+|roub\w+|fraude|burla|advogad\w+|pol[ií]cia|ziekenhuis|gewond\w*|discriminatie|oplichting|advocaat|politie)\b", re.I)
PROMISE = re.compile(r"\b(refund\w*|compensat\w+|voucher|discount|free (meal|night|item)|reembols\w+|indemniza\w+|desconto|terugbetal\w+|korting|erstatt\w+|rabatt|rembours\w+)\b", re.I)
ORDER = ["Low", "Medium", "High", "Critical"]


class Input(AgentInput):
    business_name: str = Field(min_length=2, max_length=200)
    business_type: str = Field(min_length=2, max_length=200)
    platform: Literal["Google", "Trustpilot", "TripAdvisor", "Facebook", "Yelp", "Other"] = "Google"
    customer_name: str = Field("", max_length=200)
    rating: int = Field(ge=1, le=5)
    review: str = Field(min_length=3, max_length=8000)
    review_date: date | None = None
    manager_email: str = Field("", max_length=200)
    contact_channel: str = Field("", max_length=300, description="Public contact to invite the customer to, for example an email or phone")
    previous_complaints: list[str] = Field([], max_length=100)
    additional_context: str = Field("", max_length=3000)
    authorised_offer: str = Field("", max_length=500, description="Compensation the manager already approved")


class Pattern(BaseModel):
    pattern: str
    quote: str = Field(description="Copied from one of the previous complaints")


class Output(BaseModel):
    category: str
    issues: list[str]
    customer_feeling: str
    severity: Literal["Low", "Medium", "High", "Critical"]
    severity_reason: str
    public_reply: str
    email_subject: str
    email_body: str
    actions_now: list[str]
    actions_later: list[str]
    patterns: list[Pattern]


class CrisisFeedback(Agent):
    id, name, tagline = "10", "Crisis Feedback Manager", "Drafts the reply to a bad review and the note for the manager"
    Input, Output = Input, Output
    instructions = """
You help a business answer a negative review.
- Public reply: at most 90 words, sounds like a person, names the actual complaint and does not get defensive.
- Say sorry for the experience. Make clear that these are the words of the customer, for example "the wait you describe". Do not confirm facts nobody checked, blame anyone or explain internal problems.
- Offer compensation only if an authorised offer is supplied. Never invent contact details: use the contact channel supplied, or invite the customer to talk to the team.
- When the review is about health, injury, crime or discrimination, the public reply does not repeat those details and does not say sorry for them as facts. It says that we take the message very seriously and gives the contact.
- No private data in the public reply. For health businesses, never confirm that the person was a patient.
- Internal email: short, with the facts, the open questions and what to do today. Causes are hypotheses.
- Patterns: only with a quote from a previous complaint."""

    def prepare(self, inp, ctx):
        flags = sorted({m.group(0).lower() for m in SERIOUS.finditer(inp.review)})
        floor = "High" if flags else "Medium" if inp.rating == 1 else "Low"
        if inp.review_date and inp.review_date > ctx.today:
            ctx.warn("The review date is in the future.")
        if not inp.contact_channel:
            ctx.warn("No public contact was supplied, so the reply cannot say where to write. Add an email or phone before you publish.")
        if inp.rating >= 4:
            ctx.warn("This rating is positive. The agent is made for negative reviews.")
        info = self.lines(business=inp.business_name, type=inp.business_type, platform=inp.platform, customer=inp.customer_name, rating=f"{inp.rating} of 5", review_date=inp.review_date, contact_channel=inp.contact_channel,
                          authorised_offer=inp.authorised_offer, additional_context=inp.additional_context)
        prev = "\n".join(f"{n}. {c}" for n, c in enumerate(inp.previous_complaints, 1))
        if flags:
            ctx.need_review("Serious topic in the review: a manager must read it before any reply")
        return Prepared({"serious_words": flags, "minimum_severity": floor}, f"{info}\n\nREVIEW\n{inp.review}\n\nPREVIOUS COMPLAINTS\n{prev or 'None'}")

    def check(self, inp, prep, out, ctx):
        floor = prep.facts["minimum_severity"]
        if ORDER.index(out.severity) < ORDER.index(floor):
            out.severity, out.severity_reason = floor, f"Raised to {floor} by the fixed rules. {out.severity_reason}"
        if out.severity == "Critical":
            ctx.need_review("Critical severity")
        if not inp.authorised_offer and PROMISE.search(out.public_reply):
            ctx.warn("The public reply mentions compensation that nobody authorised.")
            ctx.need_review("Unauthorised promise in the reply")
        repeated = sorted({m.group(0).lower() for m in SERIOUS.finditer(out.public_reply)})
        if repeated:
            ctx.warn(f"The public reply repeats serious details ({', '.join(repeated)}). That can read as an admission. Take them out.")
        allowed = norm(prep.content)
        loose = [c for c in EMAIL.findall(out.public_reply) + URL.findall(out.public_reply) if norm(c) not in allowed]
        if loose:
            ctx.warn(f"The public reply contains contact details you did not supply: {', '.join(loose)}.")
            ctx.need_review("Unknown contact details in the reply")
        prev = "\n".join(inp.previous_complaints)
        out.patterns = [p for p in out.patterns if quote_in(p.quote, prev)]
        for p in out.patterns:
            ctx.cite(p.quote, "Previous complaint")
        return out

    def report(self, inp, prep, out):
        return "\n\n".join([f"# Review report: {inp.business_name}", f"- Platform: {inp.platform}\n- Rating: {inp.rating} of 5\n- Date: {inp.review_date or 'Not provided'}\n- Topic: {out.category}\n- Severity: **{out.severity}**. {out.severity_reason}",
                            "## What went wrong, according to the customer\n\n" + bullets(out.issues), f"## Public reply\n\n{out.public_reply}", f"## Email to the manager\n\n- To: {inp.manager_email or 'Not provided'}\n- Subject: {out.email_subject}\n\n{out.email_body}",
                            "## Today\n\n" + bullets(out.actions_now), "## Later\n\n" + bullets(out.actions_later),
                            "## Repeated complaints\n\n" + (bullets(f"{p.pattern.rstrip('. ')}: \"{p.quote}\"" for p in out.patterns) if out.patterns else "No pattern can be shown with the complaints supplied.")])

    @classmethod
    def example(cls):
        return dict(business_name="Bella Luna", business_type="Restaurant", customer_name="Alex", rating=1, review="Fifty minutes for cold pasta. The waiter rolled his eyes. Never again.", review_date="2025-01-10", previous_complaints=["We waited almost an hour for the main course."])

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(category="Service", issues=["Long wait", "Cold food"], customer_feeling="Angry", severity="Low", severity_reason="One visit.", public_reply="Hi Alex, we are sorry about the wait and the cold pasta. We would like to hear more.", email_subject="1-star review", email_body="Please check the shift.",
                    actions_now=["Reply"], actions_later=["Check waiting times"], patterns=[dict(pattern="Waiting", quote="We waited almost an hour for the main course.")])
