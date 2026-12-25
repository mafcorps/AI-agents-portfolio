import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, norm, table


NOTE = re.compile(r"\b(approved (repair|moment|photo|video|footage)|not (provided|supplied|confirmed)|if you have (an? )?(approved|permission)|without (claiming|implying)|not making claims|the (briefing|research)|niet aangeleverd|voegen we (niet|geen)|met zekerheid|als we de informatie|geen informatie|laten we alleen zien dat|n[aã]o (foi|foram) (indicad|fornecid)\w+|podemos dizer com certeza|n[aã]o temos informa\w+)\b", re.I)


class Input(AgentInput):
    business_name: str = Field(min_length=2, max_length=200)
    industry: str = Field(min_length=2, max_length=300)
    business_description: str = Field(min_length=10, max_length=4000)
    products_services: str = Field(min_length=3, max_length=3000)
    target_audience: str = Field(min_length=3, max_length=2000)
    platforms: Literal["TikTok", "Instagram", "Both"] = "Both"
    tone: Literal["Professional", "Casual", "Educational", "Humorous", "Luxury", "Inspirational"] = "Casual"
    objective: Literal["Brand Awareness", "Engagement", "Lead Generation", "Sales", "Community Growth"] = "Engagement"
    days: Literal[7, 14, 30] = 30
    additional_info: str = Field("", max_length=3000)


class Day(BaseModel):
    day: int
    platform: Literal["TikTok", "Instagram"]
    pillar: str
    format: str
    title: str
    hook: str
    script: str
    caption: str
    hashtags: Annotated[list[str], Field(max_length=8)]
    call_to_action: str
    production_note: str


class Plan(BaseModel):
    summary: str
    pillars: Annotated[list[str], Field(min_length=4, max_length=6)]
    trends: list[str] = Field(description="Only trends found in the research, each ending with its URL. Empty when there is none.")
    ask_the_owner: Annotated[list[str], Field(min_length=3, max_length=6)] = Field(description="Questions whose answers would make the scripts more personal")
    kpis: Annotated[list[str], Field(min_length=3, max_length=6)]
    opportunities: Annotated[list[str], Field(min_length=3, max_length=3)]


class Batch(BaseModel):
    days: list[Day]


class Output(Plan):
    days: list[Day]


class ContentPulse(Agent):
    id, name, tagline = "02", "Content Pulse", "Plans up to 30 days of short videos with scripts and captions"
    needs = ("ai", "search (optional)")
    Input, Output = Input, Output
    instructions = """
You are a social media strategist for short video.
- Everything must fit this business, its audience, tone and objective. No idea that would fit any business.
- Scripts have 60 to 120 words, open with the hook, and can be filmed with a phone.
- A script holds only the words the person says out loud. It teaches, shows or tells one concrete thing about the products of this business. Never put notes to the owner, doubts, rules or missing information in a script: those go in production_note.
- A question to the audience closes a script. It is not the whole script.
- Teach with substance. You may use widely known, safe, general knowledge of the trade, such as why sourdough keeps longer or how to store bread. Never as a claim about how this business works, and never about health, money or law. In production_note, tell the owner which general statements to confirm.
- Every script gives the viewer something to learn, try or picture. "We just show it today" is not a script.
- summary, pillars, scripts and captions are for the public or the client: never write there what you do not know. Put that in ask_the_owner.
- A trend may be named only if it is in the research, with its link. Never invent sounds, statistics or trends.
- Mix teaching, showing work, answering questions, stories, community and a few direct offers."""
    BATCH = 10

    def prepare(self, inp, ctx):
        found = []
        if ctx.search_client:
            found = ctx.search(f"{inp.industry} short video trends TikTok Instagram Reels", time_range="month", max_results=8)
        else:
            ctx.warn("Web search is not configured, so the plan has no current trends.")
        info = self.lines(business=inp.business_name, industry=inp.industry, description=inp.business_description, products=inp.products_services, audience=inp.target_audience,
                          platforms=inp.platforms, tone=inp.tone, objective=inp.objective, additional_information=inp.additional_info)
        res = "\n\n".join(f"[{r['url']}] {r['title']} ({r['date'] or 'no date'})\n{r['content'][:700]}" for r in found)
        return Prepared({"sources": [r["url"] for r in found]}, f"BUSINESS\n{info}\n\nRESEARCH\n{res or 'None'}")

    def generate(self, inp, prep, ctx):
        base = f"<input>\n{self.fence(prep.content)}\n</input>"
        plan = ctx.ask(self.system(inp, ctx), base + "\n\nWrite the strategy. Do not write the days yet.", Plan)
        days: list[Day] = []
        while len(days) < inp.days:
            first, last = len(days) + 1, min(len(days) + self.BATCH, inp.days)
            used = "\n".join(d.title for d in days) or "None"
            ask = f"{base}\n\nContent pillars: {'; '.join(plan.pillars)}\nTitles already used: {used}\n\nWrite days {first} to {last}, one entry per day, with new ideas."
            got = {d.day: d for d in ctx.ask(self.system(inp, ctx), ask, Batch).days if first <= d.day <= last}
            missing = [n for n in range(first, last + 1) if n not in got]
            if missing:
                again = ctx.ask(self.system(inp, ctx), f"{ask}\n\nWrite only these days: {missing}", Batch).days
                got.update({d.day: d for d in again if d.day in missing})
            if any(n not in got for n in range(first, last + 1)):
                from ..core.errors import AgentError
                raise AgentError("AI_OUTPUT_INVALID", "The AI skipped days in the plan. Try again.", True)
            days += [got[n] for n in range(first, last + 1)]
        return Output(**plan.model_dump(), days=days)

    def check(self, inp, prep, out, ctx):
        ok = [t for t in out.trends if any(u in t for u in prep.facts["sources"])]
        if len(ok) < len(out.trends):
            ctx.warn(f"{len(out.trends) - len(ok)} trend(s) without a source were removed.")
        out.trends = ok
        titles = [norm(d.title) for d in out.days]
        repeated = sorted({t for t in titles if titles.count(t) > 1})
        if repeated:
            ctx.warn(f"Repeated titles: {', '.join(repeated)}.")
        notes = [str(d.day) for d in out.days if NOTE.search(f"{d.script} {d.caption}")]
        if notes:
            ctx.warn(f"Notes to the owner slipped into the script or caption of day {', '.join(notes)}. Rewrite them.")
            ctx.need_review("A script contains notes that must not be said on camera")
        if inp.platforms != "Both" and any(d.platform != inp.platforms for d in out.days):
            ctx.warn(f"Some days were moved to {inp.platforms}, the platform you chose.")
            for d in out.days:
                d.platform = inp.platforms
        return out

    def report(self, inp, prep, out):
        o = [f"# {inp.days}-day plan for {inp.business_name}", out.summary, "## Content pillars\n\n" + bullets(out.pillars), "## Trends with a source\n\n" + bullets(out.trends),
             "## Calendar\n\n" + table(["Day", "Platform", "Pillar", "Title"], [[d.day, d.platform, d.pillar, d.title] for d in out.days])]
        for d in out.days:
            o.append(f"### Day {d.day}: {d.title}\n\n- Format: {d.format}\n- Hook: {d.hook}\n- Script: {d.script}\n- Caption: {d.caption}\n- Hashtags: {' '.join(d.hashtags)}\n- Call to action: {d.call_to_action}\n- Filming: {d.production_note}")
        return "\n\n".join(o + ["## Ask the owner\n\n" + bullets(out.ask_the_owner), "## What to measure\n\n" + bullets(out.kpis), "## Biggest opportunities\n\n" + bullets(out.opportunities)])

    sample_results = [{"title": "Short video formats", "url": "https://example.com/trends", "date": "2026-12-01", "content": "Repair videos with a before and after are popular."}]

    @classmethod
    def example(cls):
        return dict(business_name="Fietslab", industry="Bike repair", business_description="Mobile bike repair in The Hague.", products_services="Repairs at home", target_audience="Parents who cycle", platforms="Both", days=14)

    @classmethod
    def sample_output(cls, system, user, schema):
        if schema is Plan:
            return dict(summary="Show honest repairs.", pillars=["Quick fixes", "Before and after", "Questions", "The person"], trends=["Before and after repairs https://example.com/trends"], ask_the_owner=["Which repair do you do most?", "What do customers always ask?", "What are you proud of?"], kpis=["Saves", "Profile visits", "Bookings"], opportunities=["Winter checks", "School runs", "Neighbourhood groups"])
        a, b = map(int, re.search(r"Write days (\d+) to (\d+)", user).groups())
        return dict(days=[dict(day=i, platform="TikTok" if i % 2 else "Instagram", pillar="Quick fixes", format="Talking hands", title=f"Fix number {i}", hook="Your brakes squeak?", script="Show the brake pad.", caption="Try this.", hashtags=["#bike"], call_to_action="Save this", production_note="Film close up") for i in range(a, b + 1)])
