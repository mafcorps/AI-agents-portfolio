from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, norm, numbers, quote_in, URL


class Input(AgentInput):
    brand_name: str = Field(min_length=2, max_length=200)
    article_title: str = Field("", max_length=300)
    article_url: str = Field("", max_length=800)
    article_text: str = Field("", max_length=60_000)
    target_audience: str = Field(min_length=3, max_length=1000)
    product_service: str = Field("", max_length=1000)
    tone: Literal["Professional", "Friendly", "Educational", "Persuasive", "Bold", "Informal"] = "Friendly"
    main_cta: str = Field(min_length=2, max_length=300)

    @model_validator(mode="after")
    def _source(self):
        if not self.article_url and len(self.article_text) < 200:
            raise ValueError("send article_url, or article_text with at least 200 characters")
        return self


class Slide(BaseModel):
    headline: str
    text: str
    visual: str


class Output(BaseModel):
    central_message: str
    key_quotes: Annotated[list[str], Field(min_length=1, max_length=5)] = Field(description="Sentences copied from the article that support the central message")
    thread: Annotated[list[str], Field(min_length=8, max_length=12)]
    carousel: Annotated[list[Slide], Field(min_length=8, max_length=10)]
    email_subjects: Annotated[list[str], Field(min_length=3, max_length=3)]
    email_preview: str
    email_body: str


class ContentForge(Agent):
    id, name, tagline = "03", "ContentForge", "Turns one article into an X thread, a LinkedIn carousel and a sales email"
    needs = ("ai", "article reader (only for links)")
    Input, Output = Input, Output
    instructions = """
You turn one article into three pieces: an X thread, a LinkedIn carousel and a sales email.
- The article is the only source of facts. No statistic, date, quote or trend from anywhere else.
- Thread: 8 to 12 posts, each at most 270 characters, without numbering.
- The call to action always stands as its own sentence, never after a comma.
- Carousel: 8 to 10 slides with one idea each, at most 40 words per slide.
- Email: about the reader's problem, not a summary of the article.
- The last post, the last slide and the email must contain the main CTA exactly as written. No other offer and no invented link.
- If the article does not mention the product, do not describe its features."""

    def prepare(self, inp, ctx):
        text = inp.article_text if len(inp.article_text) >= 200 else ctx.reader.read(inp.article_url)
        info = self.lines(brand=inp.brand_name, article_title=inp.article_title, audience=inp.target_audience, product_or_service=inp.product_service, tone=inp.tone, main_CTA=inp.main_cta)
        return Prepared({"source": inp.article_url or "Text supplied"}, f"{info}\n\nARTICLE\n{text}")

    def check(self, inp, prep, out, ctx):
        good = [q for q in out.key_quotes if quote_in(q, prep.content)]
        if len(good) < len(out.key_quotes):
            ctx.warn("A quote that is not in the article was removed.")
        out.key_quotes = good
        for q in good:
            ctx.cite(q, prep.facts["source"])
        for n, p in enumerate(out.thread, 1):
            if len(p) > 280:
                ctx.warn(f"Post {n} has {len(p)} characters. X allows 280.")
        everything = " ".join(out.thread + [s.headline + " " + s.text for s in out.carousel] + out.email_subjects + [out.email_preview, out.email_body])
        extra = sorted(set(numbers(everything)) - set(numbers(prep.content)))
        if extra:
            ctx.warn(f"Numbers that are not in the article: {', '.join(extra)}.")
            ctx.need_review("Unsupported numbers in the content")
        for where, t in (("thread", out.thread[-1]), ("carousel", out.carousel[-1].headline + " " + out.carousel[-1].text), ("email", out.email_body)):
            if norm(inp.main_cta) not in norm(t):
                ctx.warn(f"The exact CTA is missing from the end of the {where}." if where != "email" else "The exact CTA is missing from the email.")
        links = [u for u in URL.findall(everything) if u.rstrip(".,") not in prep.content and u.rstrip(".,") != inp.article_url]
        if links:
            ctx.warn(f"Links that you did not supply: {', '.join(links)}.")
            ctx.need_review("Unsupported links in the content")
        return out

    def report(self, inp, prep, out):
        return "\n\n".join([f"# ContentForge: {inp.article_title or inp.brand_name}", f"**Central message:** {out.central_message}",
                            "## X thread\n\n" + "\n\n".join(f"{n}/{len(out.thread)} {p}" for n, p in enumerate(out.thread, 1)),
                            "## LinkedIn carousel\n\n" + "\n\n".join(f"**Slide {n}: {s.headline}**\n\n{s.text}\n\n*Visual: {s.visual}*" for n, s in enumerate(out.carousel, 1)),
                            f"## Sales email\n\nSubjects:\n\n{bullets(out.email_subjects)}\n\nPreview: {out.email_preview}\n\n{out.email_body}",
                            "## Sentences from the article\n\n" + bullets(out.key_quotes)])

    ARTICLE = ("Most small shops lose time answering the same questions. We counted the messages of a bakery for one week and 42 of 60 asked about opening hours, prices or allergens. "
               "After the bakery put those three answers on its website, the messages dropped to 25 a week. The owner now spends the morning baking, not typing.")

    @classmethod
    def example(cls):
        return dict(brand_name="Storefront Studio", article_title="Three answers", article_text=cls.ARTICLE, target_audience="Owners of small shops", product_service="Websites", main_cta="Ask for a free preview")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(central_message="Three answers on a website save hours.", key_quotes=["Most small shops lose time answering the same questions."], thread=["Same questions, every day."] * 8 + ["Ask for a free preview"],
                    carousel=[dict(headline="42 of 60 messages", text="Asked the same three things.", visual="Phone")] * 8 + [dict(headline="Next step", text="Ask for a free preview", visual="Shop door")],
                    email_subjects=["Fewer messages", "Three answers", "More time to bake"], email_preview="One small change", email_body="You answer the same questions all day. Ask for a free preview")
