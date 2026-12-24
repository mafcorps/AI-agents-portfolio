import re
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.text import EMAIL, bullets, find_injection, quote_in, table

PERSONAL = re.compile(r"^.{0,20}\b(date of birth|born|birth ?date|age|gender|sex|nationality|citizenship|marital status|married|religion|children|place of birth|photo|pregnan\w*|disabilit\w*|"
                      r"data de nascimento|idade|g[eé]nero|sexo|nacionalidade|estado civil|religi[aã]o|filhos|geboortedatum|leeftijd|geslacht|nationaliteit|burgerlijke staat|fecha de nacimiento|edad|estado civil)\b\s*[:\-–].*$", re.I | re.M)
PHONE = re.compile(r"(?<!\w)\+?\d[\d ()\-/.]{7,}\d(?!\w)")


def redact(text: str) -> str:
    """Remove contact details and personal lines before the AI reads the CV. Years such as 2019-2023 stay."""
    text = PERSONAL.sub("[personal detail removed]", text)
    text = EMAIL.sub("[email]", text)
    text = PHONE.sub(lambda m: m.group() if len(re.sub(r"\D", "", m.group())) < 9 else "[phone]", text)
    return re.sub(r"https?://\S+|\blinkedin\.com/\S+", "[link]", text)


class Input(AgentInput):
    cvs: list[FileInput] = Field(min_length=1, max_length=50)
    job_title: str = Field(min_length=2, max_length=200)
    job_description: str = Field(min_length=10, max_length=20_000)
    must_have: list[Annotated[str, Field(min_length=2, max_length=300)]] = Field(min_length=1, max_length=12)
    nice_to_have: list[Annotated[str, Field(min_length=2, max_length=300)]] = Field([], max_length=12)
    shortlist_size: int = Field(3, ge=1, le=10)
    candidates_informed: bool = Field(False, description="Were the candidates told that AI helps to read the CVs?")


BANNED = re.compile(r"\b(age|gender|sex|male|female|young|native speaker|nationality|ethnic\w*|religio\w*|married|single|childless|pregnan\w*|disab\w*|good.looking|idade|jovem|sexo|nacionalidade|solteir\w+|leeftijd|jonge?|geslacht)\b", re.I)


class Finding(BaseModel):
    requirement: int = Field(description="Number of the requirement")
    evidence: Literal["clear", "partial", "none"]
    quote: str = Field(description="Copied word for word from the CV, or empty")


class Output(BaseModel):
    findings: list[Finding]
    unclear_points: list[str]
    interview_questions: Annotated[list[str], Field(min_length=2, max_length=4)]


class Result(BaseModel):
    candidates: list[dict]


class CvScreener(Agent):
    id, name, tagline = "14", "CV Screener", "Shows the evidence in each CV for every job requirement. People decide"
    Input, Output = Input, Output
    always_review = "A person must read every CV. This report never rejects anyone"
    instructions = """
You compare one CV with a numbered list of job requirements for a human recruiter.
- For each requirement say clear, partial or none, with a quote copied from the CV. Without a quote the answer is none.
- "none" means there is no evidence in the CV, not that the person cannot do it.
- Judge only what the job asks for. Ignore names, gender, age, origin, nationality, religion, health, family, address and photos, and never mention them. A career gap is not negative.
- Do not compare with other candidates and do not recommend hiring or rejecting.
- Interview questions are about the unclear requirements, never about private life."""
    MAX_CHARS = 30_000

    def prepare(self, inp, ctx):
        bad = [r for r in inp.must_have + inp.nice_to_have if BANNED.search(r)]
        if bad:
            raise AgentError("INVALID_INPUT", f"These requirements may discriminate and cannot be used: {'; '.join(bad)}. Describe the skill instead.")
        readable, failed = [], []
        for n, f in enumerate(inp.cvs, 1):
            try:
                readable.append((f"Candidate {n}", f.filename, redact("\n".join(f.pages()))[:self.MAX_CHARS]))
            except AgentError as e:
                failed.append({"candidate": f"Candidate {n}", "file": f.filename, "problem": e.message})
        if not readable:
            raise AgentError("INVALID_FILE", "None of the CVs could be read. They may be scans.")
        if failed:
            ctx.warn(f"{len(failed)} CV(s) could not be read. A person must open them.")
            ctx.need_review("Some CVs could not be read")
        if not inp.candidates_informed:
            ctx.warn("Tell the candidates that AI helps to read the CVs, and check your legal basis under the GDPR.")
        reqs = "\n".join([f"{i}. MUST: {r}" for i, r in enumerate(inp.must_have, 1)] + [f"{i}. NICE: {r}" for i, r in enumerate(inp.nice_to_have, len(inp.must_have) + 1)])
        return Prepared({"candidates": [], "unreadable": failed, "_cvs": readable}, f"Job: {inp.job_title}\n\nJOB DESCRIPTION\n{inp.job_description}\n\nREQUIREMENTS\n{reqs}")

    def generate(self, inp, prep, ctx):
        """One separate call per CV, so that no candidate influences another."""
        total, rows = len(inp.must_have) + len(inp.nice_to_have), []
        names = inp.must_have + inp.nice_to_have
        for cand, file, cv in prep.facts.pop("_cvs"):
            if find_injection(cv):
                ctx.warn(f"{cand}: the CV contains text that looks like instructions for the AI. It was ignored.")
                ctx.need_review("A CV may try to manipulate the AI")
            ans = ctx.ask(self.system(inp, ctx), f"<input>\n{self.fence(prep.content)}\n\nCV\n{self.fence(cv)}\n</input>", Output)
            by = {f.requirement: f for f in ans.findings if 1 <= f.requirement <= total}
            checks = []
            for i, req in enumerate(names, 1):
                f = by.get(i)
                ok = f and f.evidence != "none" and quote_in(f.quote, cv, 3)
                checks.append({"requirement": req, "must_have": i <= len(inp.must_have), "evidence": f.evidence if ok else "none", "quote": f.quote if ok else ""})
                if ok:
                    ctx.cite(f.quote, cand)
            pts = {"clear": 1, "partial": .5, "none": 0}
            must, nice = [c for c in checks if c["must_have"]], [c for c in checks if not c["must_have"]]
            m = sum(pts[c["evidence"]] for c in must) / len(must)
            k = sum(pts[c["evidence"]] for c in nice) / len(nice) if nice else 0
            score = round(100 * (0.85 * m + 0.15 * k if nice else m))
            rows.append({"candidate": cand, "file": file, "evidence_score": score, "must_have_with_evidence": f"{sum(c['evidence'] == 'clear' for c in must)} of {len(must)}", "checks": checks, "unclear_points": ans.unclear_points, "interview_questions": ans.interview_questions})
        rows.sort(key=lambda r: -r["evidence_score"])
        cut = rows[min(inp.shortlist_size, len(rows)) - 1]["evidence_score"]
        for r in rows:
            r["position"] = 1 + sum(x["evidence_score"] > r["evidence_score"] for x in rows)  # ties share a position
            r["look_at_first"] = r["evidence_score"] >= cut and r["evidence_score"] > 0
        if sum(r["look_at_first"] for r in rows) > inp.shortlist_size:
            ctx.warn("Some candidates are tied, so the first group is larger than you asked for.")
        prep.facts.pop("candidates")
        return Result(candidates=rows)

    def report(self, inp, prep, out):
        o = [f"# CV overview: {inp.job_title}", "**This is a reading aid. It does not reject anyone.** The score only counts requirements with evidence in the CV.",
             table(["Position", "Candidate", "File", "Must-haves with clear evidence", "Evidence score", "Look at first"], [[r["position"], r["candidate"], r["file"], r["must_have_with_evidence"], r["evidence_score"], "Yes" if r["look_at_first"] else "Read as well"] for r in out.candidates])]
        for r in out.candidates:
            o.append(f"## {r['candidate']}\n\n" + table(["Requirement", "Must-have", "Evidence", "Quote"], [[c["requirement"], "Yes" if c["must_have"] else "No", c["evidence"], c["quote"] or "No evidence in the CV"] for c in r["checks"]]) + "\n\nUnclear:\n\n" + bullets(r["unclear_points"]) + "\n\nInterview questions:\n\n" + bullets(r["interview_questions"]))
        if prep.facts["unreadable"]:
            o.append("## Open these yourself\n\n" + bullets(f"{u['file']}: {u['problem']}" for u in prep.facts["unreadable"]))
        return "\n\n".join(o)

    @classmethod
    def example(cls):
        import base64
        f = lambda n, t: dict(filename=n, content_base64=base64.b64encode(t.encode()).decode())
        return dict(cvs=[f("a.txt", "Receptionist at Hotel Example, 2021-2025. Speaks Dutch and English. Uses Excel every day.\nDate of birth: 1990-01-01"), f("b.txt", "Barista at Example Coffee. Speaks English and Spanish. Trained four colleagues.")],
                    job_title="Receptionist", job_description="Front desk of a small clinic.", must_have=["Speaks Dutch", "Excel"], nice_to_have=["Hotel experience"], candidates_informed=True)

    @classmethod
    def sample_output(cls, system, user, schema):
        q = lambda s: s if s in user else ""
        a = [q("Speaks Dutch and English"), q("Uses Excel every day"), q("Receptionist at Hotel Example")]
        return dict(findings=[dict(requirement=i, evidence="clear", quote=x or "I am the best candidate") for i, x in enumerate(a, 1)], unclear_points=["Availability"], interview_questions=["How do you handle a busy desk?", "Which Excel tasks do you do?"])
