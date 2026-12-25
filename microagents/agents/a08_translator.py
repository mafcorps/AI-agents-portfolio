import re
from decimal import Decimal
from collections import Counter
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.labels import translate
from ..core.text import bullets, chunks, norm, numbers, table

Lang = Literal["English", "Portuguese", "Spanish", "French", "German", "Italian", "Dutch", "Chinese", "Japanese"]


class Term(BaseModel):
    source: str = Field(min_length=1, max_length=200)
    target: str = Field(min_length=1, max_length=200)


class Input(AgentInput):
    file: FileInput | None = None
    text: str = Field("", max_length=200_000)
    source_language: Lang | Literal["Detect"] = "Detect"
    target_language: Lang
    industry: str = Field("General", max_length=200)
    specialisation: str = Field("", max_length=300)
    glossary: list[Term] = Field([], max_length=300)
    style: Literal["Technical and precise", "Formal", "Simplified", "Instructional"] = "Technical and precise"
    additional_instructions: str = Field("", max_length=2000)

    @model_validator(mode="after")
    def _one(self):
        if bool(self.file) == bool(self.text):
            raise ValueError("send either file or text")
        if self.source_language == self.target_language:
            raise ValueError("source and target language are the same")
        return self


class TermUsed(BaseModel):
    original: str
    translated: str


class Part(BaseModel):
    translation: str
    terms: list[TermUsed]
    ambiguities: list[str]
    industry_matches: bool


class Output(BaseModel):
    translation: str
    terms: list[TermUsed]
    ambiguities: list[str]


class TechnicalTranslator(Agent):
    id, name, tagline = "08", "Technical Translator", "Translates technical documents and checks numbers and glossary"
    Input, Output = Input, Output
    always_review = "Technical translations need a specialist for safety, medical or legal use"
    instructions = """
You are a technical translator.
- Translate the whole DOCUMENT PART into the target language. Omit nothing, add nothing, explain nothing.
- Keep numbers, units, formulas, code, file paths, product names and the structure. Do not convert units. Write decimals the way the target language does, such as 6,5 in Portuguese.
- Use the glossary terms exactly.
- Never leave out or soften a warning.
- Do not correct mistakes in the original. List doubtful passages under ambiguities.
- industry_matches is false when the text is clearly about another field."""
    PART = 7000

    def prepare(self, inp, ctx):
        text = "\n\n".join(inp.file.pages()) if inp.file else inp.text
        parts = chunks(text, self.PART)
        return Prepared({"parts": len(parts), "characters": len(text)}, text)

    def generate(self, inp, prep, ctx):
        gl = "\n".join(f"{t.source} = {t.target}" for t in inp.glossary) or "None"
        info = self.lines(source_language=inp.source_language, target_language="European Portuguese, as in Portugal" if inp.target_language == "Portuguese" else inp.target_language, industry=inp.industry, specialisation=inp.specialisation, style=inp.style, requests=inp.additional_instructions)
        texts, terms, amb, mismatch = [], {}, [], False
        for n, part in enumerate(chunks(prep.content, self.PART), 1):
            r = ctx.ask(self.system(inp, ctx), f"<input>\n{self.fence(info)}\n\nGLOSSARY\n{self.fence(gl)}\n\nDOCUMENT PART {n}\n{self.fence(part)}\n</input>", Part)
            a, b = Counter(numbers(part)), Counter(numbers(re.sub(r"(?<![\d.,])(\d{1,3})[ \u00a0\u202f](?=\d{3}(?!\d))", r"\1", r.translation)))
            lost, new = list((a - b).elements()), list((b - a).elements())
            for x in list(new):  # 1,500 in English is 1.500 in Portuguese: the same number
                same = next((y for y in lost if Decimal(y) in (Decimal(x) * 1000, Decimal(x) / 1000) and re.search(r"\d[.,]\d{3}\b", r.translation + part)), None)
                if same:
                    lost.remove(same)
                    new.remove(x)
            if lost or new:
                ctx.warn(f"Part {n}: check the numbers. Missing: {', '.join(lost) or 'none'}. New: {', '.join(new) or 'none'}.")
                ctx.need_review("Numbers differ between the original and the translation")
            if len(r.translation) < len(part) * 0.45 and inp.target_language not in ("Chinese", "Japanese"):
                ctx.warn(f"Part {n} is much shorter than the original. Something may be missing.")
                ctx.need_review("Part of the document may be missing")
            for t in inp.glossary:
                if re.search(rf"(?<!\w){re.escape(norm(t.source))}(?!\w)", norm(part)) and norm(t.target) not in norm(r.translation):
                    ctx.warn(f"Part {n}: the glossary term \"{t.target}\" was not used for \"{t.source}\".")
            texts.append(r.translation)
            terms.update({norm(t.original): t for t in r.terms if norm(t.original) in norm(part)})
            amb += r.ambiguities
            mismatch |= not r.industry_matches
        if mismatch:
            ctx.warn(f"The document does not seem to be about {inp.industry}.")
        return Output(translation="\n\n".join(texts), terms=list(terms.values()), ambiguities=amb)

    def report(self, inp, prep, out):
        return "\n\n".join([f"# Translation into {inp.target_language}", out.translation, "---", "## Term list\n\n" + table(["Original", "Translation"], [[t.original, t.translated] for t in out.terms]), "## Passages to check\n\n" + bullets(out.ambiguities),
                            "This is not a certified translation."])

    def localise(self, report, language):
        """The translated document itself must stay exactly as it is."""
        doc, line, notes = report.rpartition("\n\n---\n\n")
        return doc + line + translate(notes, language)

    @classmethod
    def example(cls):
        return dict(text="Warning: disconnect the power before opening the pump. Maximum pressure is 6.5 bar. Replace the seal every 12 months.", source_language="English", target_language="Portuguese", industry="Engineering", glossary=[dict(source="seal", target="vedante")])

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(translation="Aviso: desligue a corrente antes de abrir a bomba. A pressão máxima é de 6,5 bar. Substitua o vedante a cada 12 meses.", terms=[dict(original="pump", translated="bomba")], ambiguities=[], industry_matches=True)
