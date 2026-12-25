import re
from typing import Annotated

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.retrieval import best_passages
from ..core.text import bullets, quote_in, words

SENSITIVE = re.compile(r"\b(allerg\w*|electric\w*|shock|fire|gas|medic\w*|dose|dosage|pregnan\w*|child\w*|baby|injur\w*|legal|refund|cancel\w*|alergi\w*|choque|inc[eê]ndio|medicament\w*|gr[aá]vida|crian[cç]a|beb[eé]|reembolso|allergie\w*|zwanger)\b", re.I)


class TextDoc(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    text: str = Field(min_length=20, max_length=200_000)


class Input(AgentInput):
    business_name: str = Field(min_length=2, max_length=200)
    question: str = Field(min_length=2, max_length=2000)
    documents: list[TextDoc] = Field([], max_length=30)
    files: list[FileInput] = Field([], max_length=10)
    support_contact: str = Field("", max_length=300)
    conversation: list[Annotated[str, Field(max_length=3000)]] = Field([], max_length=20)

    @model_validator(mode="after")
    def _some(self):
        if not self.documents and not self.files:
            raise ValueError("send at least one document or file")
        return self


class Output(BaseModel):
    status: str = Field(description="FOUND, PARTLY_FOUND, NOT_FOUND or CONFLICT")
    answer: str
    missing: str = Field(description="What the documents do not say, or empty")
    quotes: list[str]


class SmartFaq(Agent):
    id, name, tagline = "19", "Smart FAQ", "Answers customers only with what your documents say, and shows the proof"
    Input, Output = Input, Output
    instructions = """
You answer customer questions using only the passages.
- FOUND: the passages answer it. PARTLY_FOUND: they answer one part. NOT_FOUND: they do not. CONFLICT: two passages disagree.
- Every answer needs word-for-word quotes that prove it. No quote, no answer.
- Never add general knowledge, even when you are sure. Silence in the documents is not a yes or a no.
- At most 90 words, friendly and direct. For safety, health or legal topics repeat the exact rule.
- Earlier messages only help to understand the question. They are not a source."""

    def prepare(self, inp, ctx):
        docs = [(d.title, 1, d.text) for d in inp.documents] + [(f.filename, n, p) for f in inp.files for n, p in enumerate(f.pages(), 1)]
        q = " ".join(inp.conversation[-2:] + [inp.question] * 2)
        hits = best_passages(q, docs, 6)
        body = "\n\n".join(f"PASSAGE {n} ({h['doc']}, page {h['page']})\n{h['text']}" for n, h in enumerate(hits, 1))
        contact = f" Please contact {inp.support_contact}." if inp.support_contact else ""
        fallback = {"English": "I could not find this in our information.", "Portuguese": "Não encontrei isso na nossa informação.", "Spanish": "No he encontrado esto en nuestra información.", "French": "Je n'ai pas trouvé cela dans nos informations.",
                    "German": "Das habe ich in unseren Informationen nicht gefunden.", "Dutch": "Ik kon dit niet vinden in onze informatie."}[inp.language]
        contact = {"English": contact, "Portuguese": contact.replace("Please contact", "Contacte"), "Spanish": contact.replace("Please contact", "Contacte con"), "French": contact.replace("Please contact", "Contactez"),
                   "German": contact.replace("Please contact", "Kontakt:"), "Dutch": contact.replace("Please contact", "Neem contact op met")}[inp.language]
        talk = "\n".join(inp.conversation[-6:]) or "None"
        return Prepared({"final_status": "NOT_FOUND", "final_answer": fallback + contact, "sources": [], "_hits": hits}, f"Business: {inp.business_name}\n\nEARLIER MESSAGES\n{talk}\n\nQUESTION\n{inp.question}\n\nPASSAGES\n{body}", skip_ai=not hits)

    def check(self, inp, prep, out, ctx):
        f, hits = prep.facts, prep.facts["_hits"]
        src = []
        for q in out.quotes:
            h = next((h for h in hits if quote_in(q, h["text"])), None)
            if h:
                src.append({"quote": q, "document": h["doc"], "page": h["page"]})
        st = out.status.strip().upper().replace(" ", "_")
        if st in ("FOUND", "PARTLY_FOUND", "CONFLICT") and src and out.answer.strip():
            f.update(final_status=st, sources=src)
            if st == "CONFLICT":
                ctx.need_review("The documents contradict each other")
            else:
                f["final_answer"] = out.answer
            for s in src:
                ctx.cite(s["quote"], f"{s['document']}, page {s['page']}")
            if len(src) < len(out.quotes):
                ctx.warn("A quote that is not in the documents was removed.")
                ctx.need_review("Part of the proof was not real")
            if words(out.answer) > 110:
                ctx.warn("The answer is longer than 90 words.")
        elif st != "NOT_FOUND":
            ctx.warn("The AI answered without real proof, so the answer was not used.")
        if SENSITIVE.search(inp.question):
            ctx.need_review("Sensitive topic: safety, health, money or legal rights")
        out.answer, out.quotes, out.status = f["final_answer"], [s["quote"] for s in f["sources"]], f["final_status"]
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        gap = out.missing if out and out.missing else (f"Nothing in the documents answers: {inp.question}" if f["final_status"] == "NOT_FOUND" else "")
        return "\n\n".join([f"# {inp.question}", f"**{f['final_status'].replace('_', ' ')}**", f["final_answer"], "## Proof\n\n" + bullets(f"{s['document']}, page {s['page']}: \"{s['quote']}\"" for s in f["sources"])] + ([f"## Missing in your documents\n\n{gap}"] if gap else []))

    @classmethod
    def example(cls):
        return dict(business_name="Blend", question="Can I wash the jug in the dishwasher?", documents=[dict(title="Manual", text="The blender has a 2 year guarantee. Do not put the motor base in water. The jug can go in the dishwasher.")], support_contact="help@example.com")

    @classmethod
    def sample_output(cls, system, user, schema):
        q = "The jug can go in the dishwasher"
        return dict(status="FOUND" if q in user and "jug" in user.split("PASSAGES")[0] else "NOT_FOUND", answer="Yes, the jug can go in the dishwasher.", missing="", quotes=[q])
