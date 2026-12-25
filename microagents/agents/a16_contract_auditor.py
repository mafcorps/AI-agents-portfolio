import re
from typing import Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.text import bullets, norm, squash, table

TOPICS = {
    "Automatic renewal": r"renew\w*|renova\w+|verleng\w*|prorrog\w+", "Notice period": r"notice|aviso|pr[eé].?aviso|opzeg\w*|termination|den[uú]ncia", "Price changes": r"price (increase|change)|(change|increase|raise|adjust)\w* (the |its |our )?(price|fee|rate)s?|index\w+|revis[aã]o de pre[cç]o|prijs\w*",
    "Late payment": r"late payment|overdue|interest|juros|mora|rente", "Limit of liability": r"liab\w+|responsabilidade|aansprakelijk\w*", "Confidentiality": r"confidential\w*|confidencial\w*|geheimhoud\w*",
    "Data protection": r"gdpr|personal data|data protection|rgpd|dados pessoais|avg|persoonsgegevens", "Ownership of work": r"intellectual property|copyright|propriedade intelectual|direitos de autor|intellectue\w+",
    "Governing law": r"governing law|law applies|laws? of|governed by|recht van toepassing|jurisdiction|lei aplic[aá]vel|foro|toepasselijk recht"}


def locate(quote: str, pages: list[str]) -> int | None:
    """Page number where the exact words are, also when a quote runs over a page break."""
    q = squash(quote)
    if len(q) < 10:
        return None
    ns = [squash(p) for p in pages]
    for n, p in enumerate(ns, 1):
        if q in p:
            return n
    for n in range(len(ns) - 1):
        if q in ns[n] + ns[n + 1]:
            return n + 1
    return None


def page_groups(pages: list[str], size: int) -> list[list[tuple[int, str]]]:
    """Groups of whole pages under size characters. The last page of a group is repeated in the next one."""
    out, cur, n = [], [], 0
    for i, p in enumerate(pages, 1):
        if cur and n + len(p) > size:
            out.append(cur)
            cur = [cur[-1]] if len(cur[-1][1]) + len(p) <= size else []
            n = sum(len(t) for _, t in cur)
        cur.append((i, p))
        n += len(p)
    return out + [cur] if cur else out


class Input(AgentInput):
    contract: FileInput | None = None
    contract_text: str = Field("", max_length=200_000)
    my_side: Literal["Customer", "Supplier", "Employee", "Tenant", "Landlord", "Other"] = "Customer"
    contract_type: str = Field("", max_length=200)
    concerns: str = Field("", max_length=3000)

    @model_validator(mode="after")
    def _one(self):
        if bool(self.contract) == bool(self.contract_text):
            raise ValueError("send either contract or contract_text")
        return self


class Risk(BaseModel):
    clause: str = Field(description="Number or title in the contract, or empty")
    quote: str = Field(description="Copied word for word")
    meaning: str
    risk: Literal["High", "Medium", "Low"]
    kind: Literal["renewal", "notice", "price", "penalty", "liability", "termination", "exclusivity", "ownership", "data", "payment", "law", "other"]
    ask_for: str


class When(BaseModel):
    deadline: str
    what: str
    quote: str


class Output(BaseModel):
    parties: list[str]
    summary: str
    duration: str
    total_cost: str
    risks: list[Risk]
    deadlines: list[When]
    questions: list[str]
    for_the_lawyer: list[str]


class ContractAuditor(Agent):
    id, name, tagline = "16", "Contract Auditor", "Shows risky clauses, deadlines and penalties with the page and exact words"
    Input, Output = Input, Output
    always_review = "This is a reading aid, not legal advice. A lawyer should check important contracts"
    instructions = """
You help someone without legal training to read a contract from their side.
- Every risk and deadline needs a quote copied word for word. No quote, no entry.
- Explain in plain words what it can cost in money, time or rights.
- High: can cost a lot or is hard to undo. Medium: worth negotiating. Low: normal, but good to know.
- Do not calculate end dates that the text does not state. Say what they depend on.
- Never say the contract is valid, illegal, safe or unenforceable, and never tell the person to sign or not.
- This may be one part of a longer contract. Do not list something as missing."""
    PART = 60_000

    def prepare(self, inp, ctx):
        pages = inp.contract.pages() if inp.contract else [inp.contract_text]
        text = "\n".join(pages)
        if len(norm(text)) < 200:
            raise AgentError("INVALID_INPUT", "The contract is too short to analyse.")
        silent = [t for t, rx in TOPICS.items() if not re.search(rf"\b(?:{rx})\b", text, re.I)]
        info = self.lines(my_side=inp.my_side, contract_type=inp.contract_type, concerns=inp.concerns)
        return Prepared({"pages": len(pages), "topics_not_mentioned": silent, "_pages": pages, "_info": info}, f"{info}\n\n{text}")

    def generate(self, inp, prep, ctx):
        res = [ctx.ask(self.system(inp, ctx), "<input>\n" + self.fence(prep.facts["_info"]) + "\n\n" + "\n\n".join(f"PAGE {n}\n{self.fence(t)}" for n, t in g) + "\n</input>", Output) for g in page_groups(prep.facts["_pages"], self.PART)]
        first = res[0]
        for r in res[1:]:
            for k in ("parties", "risks", "deadlines", "questions", "for_the_lawyer"):
                getattr(first, k).extend(getattr(r, k))
            first.summary += " " + r.summary
        return first

    def check(self, inp, prep, out, ctx):
        pages = prep.facts["_pages"]
        gone, seen, places, risks = 0, set(), [], []
        for r in out.risks:
            pg, key = locate(r.quote, pages), norm(r.quote)
            if pg is None:
                gone += 1
            elif key not in seen:
                seen.add(key)
                risks.append((r, pg))
        risks.sort(key=lambda x: ["High", "Medium", "Low"].index(x[0].risk))
        dl = [(d, locate(d.quote, pages)) for d in out.deadlines]
        gone += sum(p is None for _, p in dl)
        out.risks, places = [r for r, _ in risks], [p for _, p in risks]
        out.deadlines = [d for d, p in dl if p]
        prep.facts["risk_pages"], prep.facts["deadline_pages"] = places, [p for _, p in dl if p]
        covered = {"renewal": "Automatic renewal", "notice": "Notice period", "price": "Price changes", "liability": "Limit of liability", "ownership": "Ownership of work", "data": "Data protection", "law": "Governing law"}
        found = {covered.get(r.kind) for r, _ in risks}
        prep.facts["topics_not_mentioned"] = [t for t in prep.facts["topics_not_mentioned"] if t not in found]
        for r, p in risks:
            ctx.cite(r.quote, f"Page {p}")
        if gone:
            ctx.warn(f"{gone} point(s) without the exact words in the contract were removed.")
        if any(r.risk == "High" for r in out.risks):
            ctx.need_review("High-risk clauses were found")
        out.parties, out.questions, out.for_the_lawyer = (list(dict.fromkeys(x)) for x in (out.parties, out.questions, out.for_the_lawyer))
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        return "\n\n".join([f"# Contract check ({inp.my_side})", out.summary, f"- Parties: {', '.join(out.parties) or 'Not clear'}\n- Duration: {out.duration or 'Not stated'}\n- Total cost: {out.total_cost or 'Not stated'}\n- Pages: {f['pages']}",
                            "## Clauses to look at\n\n" + table(["Risk", "Page", "Clause", "Exact words", "What it means", "Ask for"], [[r.risk, p, r.clause, r.quote, r.meaning, r.ask_for] for r, p in zip(out.risks, f["risk_pages"])]),
                            "## Deadlines\n\n" + table(["When", "What", "Page", "Exact words"], [[d.deadline, d.what, p, d.quote] for d, p in zip(out.deadlines, f["deadline_pages"])]),
                            "## Topics whose usual words do not appear\n\n" + bullets(f["topics_not_mentioned"]), "## Questions before signing\n\n" + bullets(out.questions), "## For a lawyer\n\n" + bullets(out.for_the_lawyer), "This is not legal advice."])

    TEXT = ("SERVICE AGREEMENT between Alfa Ltd and Corner Cafe. 1. The service costs 49 euros per month. 4.2 This agreement renews automatically for twelve months unless cancelled in writing 90 days before the end date. "
            "7.1 Late payment is charged at 5% per month. 9. The supplier may change the price at any time with seven days notice. 10. Dutch law applies.")

    @classmethod
    def example(cls):
        return dict(contract_text=cls.TEXT, my_side="Customer", contract_type="Software subscription")

    @classmethod
    def sample_output(cls, system, user, schema):
        r = lambda c, q, l, k: dict(clause=c, quote=q, meaning="It can cost you money.", risk=l, kind=k, ask_for="A shorter period")
        return dict(parties=["Alfa Ltd", "Corner Cafe"], summary="A monthly service.", duration="12 months", total_cost="49 euros per month", risks=[r("7.1", "Late payment is charged at 5% per month", "Medium", "penalty"), r("4.2", "renews automatically for twelve months unless cancelled in writing 90 days", "High", "renewal"), r("99", "The customer waives all rights forever", "High", "other")],
                    deadlines=[dict(deadline="90 days before the end date", what="Cancel in writing", quote="unless cancelled in writing 90 days before the end date")], questions=["Can the notice be 30 days?"], for_the_lawyer=["Clause 9"])
