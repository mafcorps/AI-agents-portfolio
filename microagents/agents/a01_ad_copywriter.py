from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.search import safe_url
from ..core.text import bullets, norm, numbers, table

HEADLINE, DESCRIPTION = 30, 90  # Google Ads limits


class Input(AgentInput):
    business_name: str = Field(min_length=2, max_length=200)
    website_url: str = Field("", max_length=500)
    product_service: str = Field(min_length=5, max_length=3000)
    target_audience: str = Field(min_length=3, max_length=2000)
    objective: str = Field(min_length=3, max_length=1000)
    platform: Literal["Meta Ads", "Google Ads", "Both"] = "Both"
    additional_info: str = Field("", max_length=3000)
    use_research: bool = Field(True, description="Search the web for context")


class MetaAd(BaseModel):
    angle: str
    headline: str
    primary_text: str
    description: str
    call_to_action: str
    audience: str
    creative_concept: str


class GoogleAd(BaseModel):
    angle: str
    headlines: Annotated[list[str], Field(min_length=3, max_length=3)]
    descriptions: Annotated[list[str], Field(min_length=2, max_length=2)]
    call_to_action: str
    keywords: Annotated[list[str], Field(min_length=3, max_length=10)]


class Output(BaseModel):
    meta_ads: list[MetaAd]
    google_ads: list[GoogleAd]
    recommendations: Annotated[list[str], Field(min_length=3, max_length=3)]


class AdCopywriter(Agent):
    id, name, tagline = "01", "AI Ad Copywriter", "Writes Meta and Google ads that respect the facts and the platform limits"
    needs = ("ai", "search (optional)")
    Input, Output = Input, Output
    instructions = """
You are an advertising copywriter for small and medium businesses.
Write ready-to-use ads from the business information. Use the research only for context about the market.
- Requested ads: 5 for each requested platform. Each angle answers a different reason to buy or a different doubt, and no two ads open with the same idea or say the same thing in other words. Leave the list of a platform that was not requested empty.
- Google Ads: every headline has at most 30 characters and every description at most 90 characters, spaces included.
- Never claim features, prices, results, awards or numbers that the business did not supply. Never present research about others as a fact about this business.
- No false urgency, and nothing that makes the reader feel judged for a personal characteristic.
- Finish with exactly 3 recommendations for the campaign: what to test first, what the owner must have ready, and what to measure."""

    def prepare(self, inp, ctx):
        if inp.website_url:
            safe_url(inp.website_url)
        research = []
        if inp.use_research:
            if ctx.search_client:
                research = ctx.search(f"{inp.business_name} {inp.product_service}"[:300], depth="basic", max_results=5)
            else:
                ctx.warn("Web search is not configured, so the ads use only your information.")
        info = self.lines(business=inp.business_name, website=inp.website_url, product_or_service=inp.product_service, target_audience=inp.target_audience,
                          objective=inp.objective, requested_platform=inp.platform, additional_information=inp.additional_info)
        found = "\n\n".join(f"[{r['url']}] {r['title']}\n{r['content'][:800]}" for r in research)
        return Prepared({"sources": [r["url"] for r in research]}, f"BUSINESS INFORMATION\n{info}\n\nRESEARCH ABOUT THE MARKET\n{found or 'None'}")

    def check(self, inp, prep, out, ctx):
        want_meta, want_google = inp.platform != "Google Ads", inp.platform != "Meta Ads"
        for label, want, ads in (("Meta", want_meta, out.meta_ads), ("Google", want_google, out.google_ads)):
            if want and len(ads) != 5:
                ctx.warn(f"Expected 5 {label} ads and got {len(ads)}.")
        out.meta_ads, out.google_ads = out.meta_ads if want_meta else [], out.google_ads if want_google else []
        for n, ad in enumerate(out.google_ads, 1):
            for text, limit in [(h, HEADLINE) for h in ad.headlines] + [(d, DESCRIPTION) for d in ad.descriptions]:
                if len(text) > limit:
                    ctx.warn(f"Google ad {n}: \"{text}\" has {len(text)} characters. The limit is {limit}.")
        for label, heads in (("Meta", [a.headline for a in out.meta_ads]), ("Google", [" ".join(sorted(a.headlines)) for a in out.google_ads])):
            if len({norm(h) for h in heads}) < len(heads):
                ctx.warn(f"Two {label} ads have the same headline. Change one, or the test tells you nothing.")
        given = set(numbers(prep.content.split("RESEARCH ABOUT")[0]))
        copy = " ".join([a.headline + " " + a.primary_text + " " + a.description for a in out.meta_ads] + [" ".join(a.headlines + a.descriptions) for a in out.google_ads])
        extra = sorted(set(numbers(copy)) - given)
        if extra:
            ctx.warn(f"Numbers that you did not supply appear in the ads: {', '.join(extra)}. Check them.")
            ctx.need_review("Unsupported numbers in the ads")
        return out

    def report(self, inp, prep, out):
        parts = [f"# Ads for {inp.business_name}"]
        for n, a in enumerate(out.meta_ads, 1):
            parts.append(f"## Meta ad {n}: {a.angle}\n\n**{a.headline}**\n\n{a.primary_text}\n\n- Description: {a.description}\n- Button: {a.call_to_action}\n- Audience: {a.audience}\n- Visual: {a.creative_concept}")
        for n, a in enumerate(out.google_ads, 1):
            rows = [["Headline", h, len(h)] for h in a.headlines] + [["Description", d, len(d)] for d in a.descriptions]
            parts.append(f"## Google ad {n}: {a.angle}\n\n{table(['Part', 'Text', 'Characters'], rows)}\n\n- Call to action: {a.call_to_action}\n- Keywords: {', '.join(a.keywords)}")
        parts.append("## Recommendations\n\n" + bullets(out.recommendations))
        return "\n\n".join(parts)

    sample_results = [{"title": "Cargo bikes in the city", "url": "https://example.com/cargo", "date": "", "content": "Families look for alternatives to a second car."}]

    @classmethod
    def example(cls):
        return dict(business_name="Fietslab", website_url="https://example.com", product_service="Bike repairs at your home in The Hague. 6-month guarantee on repairs.",
                    target_audience="Parents who cycle with children", objective="More repair bookings", platform="Both")

    @classmethod
    def sample_output(cls, system, user, schema):
        m = [dict(angle=f"Angle {i}", headline="Your bike, fixed at home", primary_text="We come to you in The Hague.", description="6-month guarantee", call_to_action="Book now", audience="Parents", creative_concept="Repair at a front door") for i in range(5)]
        g = [dict(angle=f"Angle {i}", headlines=["Bike repair at home", "Fixed at your door", "Book a repair"], descriptions=["We repair your bike at home in The Hague.", "Repairs with a 6-month guarantee."], call_to_action="Book now", keywords=["bike repair", "bike repair at home", "repair the hague"]) for i in range(5)]
        return dict(meta_ads=m, google_ads=g, recommendations=["Test two angles first.", "Use a photo of a real repair.", "Send clicks to a booking page."])
