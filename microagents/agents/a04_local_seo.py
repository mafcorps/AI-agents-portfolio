from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import EMAIL, URL, bullets, norm, numbers, quote_in, table


Item = Literal["address", "phone", "opening_hours", "website", "photos", "description", "services_with_prices", "booking_link"]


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
    has: list[Item] = Field([], description="Checked and present on the profile")
    missing: list[Item] = Field([], description="Checked and really absent. Anything in neither list is reported as not checked")

    @model_validator(mode="after")
    def _one_list(self):
        both = set(self.has) & set(self.missing)
        if both:
            raise ValueError(f"these items are in both has and missing: {', '.join(sorted(both))}")
        return self


CHECKLIST = {"phone": 15, "opening_hours": 15, "website": 15, "photos": 15, "description": 10, "services_with_prices": 15, "booking_link": 5, "address": 10}


FILLER = set("in the a an at near of and em no na de do da e a o in de het een en bij van".split())


class Theme(BaseModel):
    theme: str
    kind: Literal["positive", "negative"]
    quote: str = Field(description="Copied word for word from one review")


class Reply(BaseModel):
    kind: Literal["positive", "negative", "neutral"]
    text: str


class Post(BaseModel):
    week: int
    purpose: Literal["who_we_are", "one_product_or_service", "practical_information", "answer_a_common_question"]
    title: str
    text: str
    call_to_action: str
    visual: str


class Output(BaseModel):
    profile_description: str = Field(description="Ready to paste in the Google profile. 120 to 750 characters")
    findings: Annotated[list[str], Field(min_length=2, max_length=8)]
    keywords: Annotated[list[str], Field(min_length=10, max_length=10)]
    review_themes: list[Theme] = Field(description="Empty when there are no reviews")
    reply_templates: Annotated[list[Reply], Field(min_length=3, max_length=3)]
    posts: Annotated[list[Post], Field(min_length=4, max_length=4)]
    ask_the_owner: Annotated[list[str], Field(min_length=3, max_length=6)] = Field(description="Questions whose answers would make the texts more specific")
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
- Findings: concrete gaps first. Items under "Missing" were checked and are absent. Items under "Not checked" are unknown: never call them missing, only ask to check them. Read the profile text too, for example a day without hours, such as Sunday, or a link that goes to the wrong place.
- profile_description: the finished text for the profile, 120 to 750 characters, first what the business is and where. Only facts you were given. With few facts keep it short: never say the same thing twice, name the place once. No links, phone numbers, prices or offers, because Google does not want them there.
- Give exactly 10 keywords, 3 reply templates, 4 posts and 5 things to measure.
- Write like the owner would talk. Never use labels from the form, such as "physical store", and no praise that you were not given, such as "friendly" or "cosy".
- Keywords: ten really different searches: the type of business, single products or services, the area, the occasion and the need. The street name at most once, and never the same words in another order. What a customer would really type. No search volumes or ranking claims.
- Review themes need a quote copied from a review. Without reviews, leave the list empty.
- Reply templates: one positive, one negative, one neutral. No refunds, no admission of facts nobody checked.
- Posts: weeks 1 to 4, each with another purpose and another opening. Do not repeat the address in every post. No invented offers, dates or prices.
- ask_the_owner: what you would need to know to make these texts more specific, such as best sellers, prices or the story behind the shop.
- kpis: short names of things to measure, such as calls or website clicks.
- Never suggest fake reviews, paying for reviews or asking only happy customers."""

    def prepare(self, inp, ctx):
        need = {k: v for k, v in CHECKLIST.items() if not (k == "address" and inp.business_type in ("Online", "Service area"))}
        say = lambda keys: [k.replace("_", " ") for k in need if k in keys]
        missing, unknown = say(inp.missing), say(set(need) - set(inp.has) - set(inp.missing))
        checked = sum(v for k, v in need.items() if k in inp.has or k in inp.missing)
        score = None if unknown else round(100 * sum(v for k, v in need.items() if k in inp.has) / checked)
        if unknown:
            ctx.warn(f"Not checked: {', '.join(unknown)}. Open the profile, put each one under has or missing, and run again to get a score.")
            ctx.need_review("Part of the profile was not checked")
        if inp.business_type == "Online":
            ctx.warn("Businesses that are only online usually cannot have a Google Business Profile. Check Google's rules first.")
        facts = {"profile_score": score, "missing_items": missing, "not_checked": unknown, "review_count": len(inp.reviews)}
        info = self.lines(business=inp.business_name, type=inp.business_type, location=inp.location, category=inp.category, services=inp.services, audience=inp.audience,
                          competitors=inp.competitors, website=inp.website_url, tone=inp.tone, goal=inp.goal, completeness_score=f"{score} out of 100" if score is not None else "Not calculated", missing=", ".join(missing) or "Nothing", not_checked=", ".join(unknown) or "Nothing")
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
        d = out.profile_description
        if len(d) > 750:
            ctx.warn(f"The profile description has {len(d)} characters. Google allows 750.")
        if URL.search(d) or EMAIL.search(d):
            ctx.warn("The profile description has a link or an email. Google does not want them there.")
        extra = sorted(set(numbers(" ".join([d] + [f"{p.title} {p.text}" for p in out.posts]))) - set(numbers(prep.content)))
        if extra:
            ctx.warn(f"Numbers that you did not supply appear in the texts: {', '.join(extra)}.")
            ctx.need_review("Unsupported numbers in the texts")
        same = {}
        for k in out.keywords:
            same.setdefault(" ".join(sorted(set(norm(k).split()) - FILLER)), []).append(k)
        twins = [v for v in same.values() if len(v) > 1]
        if twins:
            ctx.warn("Almost the same search terms: " + "; ".join(" / ".join(v) for v in twins) + ".")
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        return "\n\n".join([f"# Local search report: {inp.business_name}", (f"**Profile completeness:** {f['profile_score']} out of 100, based on what you checked." if f["profile_score"] is not None else "**Profile completeness:** no score yet, because part of the profile was not checked.") + f"\n\n- Missing: {', '.join(f['missing_items']) or 'nothing found'}\n- Not checked: {', '.join(f['not_checked']) or 'nothing'}", f"## Profile description, ready to paste\n\n{out.profile_description}\n\n{len(out.profile_description)} of 750 characters",
                            "## Findings\n\n" + bullets(out.findings), "## Keywords\n\n" + bullets(out.keywords),
                            "## What customers say\n\n" + (table(["Theme", "Type", "Quote"], [[t.theme, t.kind, t.quote] for t in out.review_themes]) if inp.reviews else "No reviews were supplied."),
                            "## Reply templates\n\n" + "\n\n".join(f"**{r.kind.capitalize()}:** {r.text}" for r in out.reply_templates),
                            "## Posts\n\n" + "\n\n".join(f"**Week {p.week}: {p.title}**\n\n{p.text}\n\n- Call to action: {p.call_to_action}\n- Visual: {p.visual}" for p in out.posts),
                            "## Ask the owner\n\n" + bullets(out.ask_the_owner), "## First 7 days\n\n" + bullets(out.first_7_days), "## First 30 days\n\n" + bullets(out.first_30_days), "## First 90 days\n\n" + bullets(out.first_90_days), "## What to measure\n\n" + bullets(out.kpis)])

    @classmethod
    def example(cls):
        return dict(business_name="Bella Napoli", location="The Hague", category="Italian restaurant", services="Pizza, pasta, takeaway", reviews=["Great pizza and friendly staff.", "We waited an hour for our food."], has=["address", "phone", "photos"], missing=["opening_hours", "website", "description", "services_with_prices", "booking_link"])

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(profile_description="Bella Napoli is an Italian restaurant in The Hague. We make pizza and pasta, to eat here or to take away.", ask_the_owner=["Which pizza sells best?", "How long is the wait at weekends?", "Who started the restaurant?"], findings=["Opening hours are missing.", "There is no website."], keywords=[f"pizza the hague {i}" for i in range(10)], review_themes=[dict(theme="Food", kind="positive", quote="Great pizza and friendly staff."), dict(theme="Invented", kind="negative", quote="The toilet was closed all night.")],
                    reply_templates=[dict(kind=k, text="Thank you for your review.") for k in ("positive", "negative", "neutral")], posts=[dict(week=i, purpose="who_we_are", title="Pizza night", text="Come by.", call_to_action="Call us", visual="Oven") for i in range(1, 5)],
                    first_7_days=["Add hours", "Add a website"], first_30_days=["Reply to reviews", "Post weekly"], first_90_days=["Check searches", "Update photos"], kpis=["Calls", "Directions", "Website clicks", "Reviews", "Searches"])
