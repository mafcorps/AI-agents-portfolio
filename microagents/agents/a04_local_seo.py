from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, quote_in, table


class Input(AgentInput):
    business_name: str = Field(min_length=2, max_length=200)
    business_type: Literal["Physical store", "Service area", "Online", "Hybrid"] = "Physical store"
    location: str = Field("", max_length=300)
    category: str = Field(min_length=2, max_length=200)
    services: str = Field(min_length=3, max_length=3000)
    audience: str = Field("", max_length=1500)
    competitors: str = Field("", max_length=1500)
    website_url: str = Field("", max_length=500)
    profile_details: str = Field("", max_length=4000, description="Text copied from the Google Business Profile")
    reviews: list[str] = Field([], max_length=100, description="One review per item, copied from the profile")
    tone: Literal["Professional", "Friendly", "Premium", "Casual"] = "Friendly"
    goal: str = Field("Get more customers", max_length=300)
    has: list[Literal["address", "phone", "opening_hours", "website", "photos", "description", "services_with_prices", "booking_link"]] = Field([], description="What the profile already has")


CHECKLIST = {"phone": 15, "opening_hours": 15, "website": 15, "photos": 15, "description": 10, "services_with_prices": 15, "booking_link": 5, "address": 10}


class Theme(BaseModel):
    theme: str
    kind: Literal["positive", "negative"]
    quote: str = Field(description="Copied word for word from one review")


class Reply(BaseModel):
    kind: Literal["positive", "negative", "neutral"]
    text: str


class Post(BaseModel):
    week: int
    title: str
    text: str
    call_to_action: str
    visual: str


class Output(BaseModel):
    findings: Annotated[list[str], Field(min_length=2, max_length=8)]
    keywords: Annotated[list[str], Field(min_length=10, max_length=10)]
    review_themes: list[Theme] = Field(description="Empty when there are no reviews")
    reply_templates: Annotated[list[Reply], Field(min_length=3, max_length=3)]
    posts: Annotated[list[Post], Field(min_length=4, max_length=4)]
    first_7_days: Annotated[list[str], Field(min_length=2, max_length=6)]
    first_30_days: Annotated[list[str], Field(min_length=2, max_length=6)]
    first_90_days: Annotated[list[str], Field(min_length=2, max_length=6)]
    kpis: Annotated[list[str], Field(min_length=5, max_length=5)]


class LocalSeo(Agent):
    id, name, tagline = "04", "Local SEO Optimizer", "Finds what is missing in a Google Business Profile and writes the improvements"
    Input, Output = Input, Output
    instructions = """
You are a local search consultant for small businesses.
- You have not opened the profile or the website. Judge only what was supplied.
- Findings: concrete gaps first. The completeness score was calculated before you. Do not change it.
- Give exactly 10 keywords, 3 reply templates, 4 posts and 5 things to measure.
- Keywords: what a customer would really type. No search volumes or ranking claims.
- Review themes need a quote copied from a review. Without reviews, leave the list empty.
- Reply templates: one positive, one negative, one neutral. No refunds, no admission of facts nobody checked.
- Posts: weeks 1 to 4. No invented offers, dates or prices.
- kpis: short names of things to measure, such as calls or website clicks.
- Never suggest fake reviews, paying for reviews or asking only happy customers."""

    def prepare(self, inp, ctx):
        need = {k: v for k, v in CHECKLIST.items() if not (k == "address" and inp.business_type in ("Online", "Service area"))}
        score = round(100 * sum(v for k, v in need.items() if k in inp.has) / sum(need.values()))
        missing = [k.replace("_", " ") for k in need if k not in inp.has]
        if inp.business_type == "Online":
            ctx.warn("Businesses that are only online usually cannot have a Google Business Profile. Check Google's rules first.")
        facts = {"profile_score": score, "missing_items": missing, "review_count": len(inp.reviews)}
        info = self.lines(business=inp.business_name, type=inp.business_type, location=inp.location, category=inp.category, services=inp.services, audience=inp.audience,
                          competitors=inp.competitors, website=inp.website_url, tone=inp.tone, goal=inp.goal, completeness_score=f"{score} out of 100", missing_items=", ".join(missing))
        reviews = "\n".join(f"Review {n}: {r}" for n, r in enumerate(inp.reviews, 1))
        return Prepared(facts, f"{info}\n\nPROFILE TEXT\n{inp.profile_details or 'Not provided'}\n\nREVIEWS\n{reviews or 'None'}")

    def check(self, inp, prep, out, ctx):
        allr = "\n".join(inp.reviews)
        good = [t for t in out.review_themes if quote_in(t.quote, allr)]
        if len(good) < len(out.review_themes):
            ctx.warn(f"{len(out.review_themes) - len(good)} review theme(s) without a real quote were removed.")
        out.review_themes = good
        for t in good:
            ctx.cite(t.quote, "Customer review")
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        return "\n\n".join([f"# Local search report: {inp.business_name}", f"**Profile completeness:** {f['profile_score']} out of 100, based on what you told us.\n\nMissing: {', '.join(f['missing_items']) or 'nothing on the checklist'}.",
                            "## Findings\n\n" + bullets(out.findings), "## Keywords\n\n" + bullets(out.keywords),
                            "## What customers say\n\n" + (table(["Theme", "Type", "Quote"], [[t.theme, t.kind, t.quote] for t in out.review_themes]) if inp.reviews else "No reviews were supplied."),
                            "## Reply templates\n\n" + "\n\n".join(f"**{r.kind.capitalize()}:** {r.text}" for r in out.reply_templates),
                            "## Posts\n\n" + "\n\n".join(f"**Week {p.week}: {p.title}**\n\n{p.text}\n\n- Call to action: {p.call_to_action}\n- Visual: {p.visual}" for p in out.posts),
                            "## First 7 days\n\n" + bullets(out.first_7_days), "## First 30 days\n\n" + bullets(out.first_30_days), "## First 90 days\n\n" + bullets(out.first_90_days), "## What to measure\n\n" + bullets(out.kpis)])

    @classmethod
    def example(cls):
        return dict(business_name="Bella Napoli", location="The Hague", category="Italian restaurant", services="Pizza, pasta, takeaway", reviews=["Great pizza and friendly staff.", "We waited an hour for our food."], has=["address", "phone", "photos"])

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(findings=["Opening hours are missing.", "There is no website."], keywords=[f"pizza the hague {i}" for i in range(10)], review_themes=[dict(theme="Food", kind="positive", quote="Great pizza and friendly staff."), dict(theme="Invented", kind="negative", quote="The toilet was closed all night.")],
                    reply_templates=[dict(kind=k, text="Thank you for your review.") for k in ("positive", "negative", "neutral")], posts=[dict(week=i, title="Pizza night", text="Come by.", call_to_action="Call us", visual="Oven") for i in range(1, 5)],
                    first_7_days=["Add hours", "Add a website"], first_30_days=["Reply to reviews", "Post weekly"], first_90_days=["Check searches", "Update photos"], kpis=["Calls", "Directions", "Website clicks", "Reviews", "Searches"])
