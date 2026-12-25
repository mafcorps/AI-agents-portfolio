import base64
import re
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, Field, model_validator

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.files import need_columns, read_csv
from ..core.text import ambiguous_amount, bullets, norm, parse_amount, table
from .a09_debt_collector import read_date

COLS = {"date": ("date", "data", "datum", "fecha"), "employee": ("employee", "name", "funcionario", "funcionário", "medewerker"), "category": ("category", "categoria", "categorie"), "vendor": ("vendor", "supplier", "merchant", "fornecedor", "leverancier"),
        "amount": ("amount", "total", "valor", "bedrag"), "currency": ("currency", "moeda", "valuta"), "receipt": ("receipt", "recibo", "bon"), "description": ("description", "descricao", "descrição", "omschrijving")}
YES = {"yes", "y", "true", "1", "sim", "ja", "si"}
GUESS = [("Travel", r"\b(uber|bolt|taxi|ns|train|comboio|ryanair|easyjet|klm|flight|airline|parking|shell|galp)\b"), ("Hotel", r"\b(hotel|booking\.com|airbnb|hostel|ibis|inn)\b"), ("Meals", r"\b(restaurant\w*|cafe|coffee|bistro|pizz\w+|bakery|lunch|dinner|starbucks|mcdonald\w*|padaria)\b"),
         ("Office", r"\b(staples|ikea|paper|printer|office)\b"), ("Software", r"\b(adobe|microsoft|google|openai|notion|github|hosting|domain|subscription)\b")]
IMAGES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".webp": "image/webp"}


class Limit(BaseModel):
    category: str = Field(min_length=2, max_length=100)
    per_expense: Decimal = Field(gt=0)


class Input(AgentInput):
    expenses: FileInput | None = Field(None, description="CSV with date, employee, vendor and amount. Category, currency and receipt are optional")
    receipts: list[FileInput] = Field([], max_length=20, description="Photos of receipts: jpg, png or webp")
    company_name: str = Field(min_length=2, max_length=200)
    currency: Literal["EUR", "USD", "GBP"] = "EUR"
    limits: list[Limit] = Field([], max_length=50)
    receipt_required_from: Decimal | None = Field(None, ge=0)

    @model_validator(mode="after")
    def _some(self):
        if not self.expenses and not self.receipts:
            raise ValueError("send a CSV, photos of receipts, or both")
        return self


class Receipt(BaseModel):
    readable: bool
    vendor: str
    date: str = Field(description="YYYY-MM-DD, or empty when it is not readable")
    total: str = Field(description="Final amount paid, digits only with a dot for cents, or empty")
    currency: str


class Choice(BaseModel):
    row: str
    category: str = Field(description="One of the allowed categories, or empty when unsure")


class Categories(BaseModel):
    choices: list[Choice]


class Question(BaseModel):
    row: str
    question: str


class Output(BaseModel):
    main_point: str
    questions: Annotated[list[Question], Field(max_length=100)]


class ExpenseAnalyst(Agent):
    id, name, tagline = "18", "Expense Analyst", "Checks expenses and receipts against the policy with exact calculations"
    Input, Output = Input, Output
    instructions = """
You explain the result of an expense check to a finance person.
- Totals and flags were calculated by the system and are final. Do not calculate, change or add any.
- questions: exactly one for every line under FLAGGED ROWS, also for possible duplicates and missing categories. Copy the row name exactly, such as CSV 3. The question is polite, neutral and about the reason. There may be a good reason. Never accuse anyone.
- main_point: one or two plain sentences on what needs attention first and the amount involved. Never write "the system" or "rows"."""
    OCR = "You read a photo of a receipt. Give the shop, date, final total and currency exactly as printed. When something is not readable, leave it empty and set readable to false if the total is unclear. Never guess a digit."
    CAT = "You put expenses into one of the allowed categories, using the vendor and the description. Use exactly the allowed names. When unsure, leave the category empty."

    def prepare(self, inp, ctx):
        rows = []
        if inp.expenses:
            data = read_csv(inp.expenses.data, COLS)
            need_columns(data, "vendor", "amount")
            rows = [{"row": f"CSV {r['_row']}", **{k: r.get(k, "") for k in COLS}} for r in data]
        for n, f in enumerate(inp.receipts, 1):
            ext = re.search(r"\.\w+$", f.filename.lower())
            if not ext or ext[0] not in IMAGES:
                raise AgentError("INVALID_FILE", f"{f.filename} is not a jpg, png or webp photo.")
            raw = f.data
            if not (raw[:3] == b"\xff\xd8\xff" or raw[:8] == b"\x89PNG\r\n\x1a\n" or raw[8:12] == b"WEBP"):
                raise AgentError("INVALID_FILE", f"{f.filename} is not a valid photo.")
            r = ctx.ask(self.system(inp, ctx, self.OCR), [{"type": "text", "text": "Read this receipt."}, {"type": "image_url", "image_url": {"url": f"data:{IMAGES[ext[0]]};base64,{base64.b64encode(raw).decode()}"}}], Receipt)
            rows.append({"row": f"Photo {n}", "date": r.date, "employee": "", "category": "", "vendor": r.vendor, "amount": r.total if r.readable else "", "currency": r.currency, "receipt": "yes", "description": f.filename, "from_photo": True})
            ctx.need_review("Amounts read from photos must be compared with the receipt")
        self.categorise(inp, rows, ctx)
        self.audit(inp, rows, ctx)
        flagged = [r for r in rows if r["flags"]]
        totals: dict = {}
        for r in rows:
            if r["value"] is not None and not r["unclear"] and r["currency"] == inp.currency:
                totals[r["category"] or "No category"] = totals.get(r["category"] or "No category", Decimal(0)) + r["value"]
        facts = {"rows": [{k: (f"{v:.2f}" if isinstance(v, Decimal) else v) for k, v in r.items() if k != "amount"} | {"amount_as_written": r["amount"]} for r in rows], "row_count": len(rows), "flag_count": sum(len(r["flags"]) for r in rows),
                 "total": f"{sum(totals.values(), Decimal(0)):.2f}", "currency": inp.currency, "totals_by_category": {k: f"{v:.2f}" for k, v in sorted(totals.items())}, "rows_outside_total": [r["row"] for r in rows if r["value"] is None or r["unclear"] or r["currency"] != inp.currency]}
        text = "\n".join(f"{r['row']} | {r['employee'] or 'unknown'} | {r['vendor']} | {r['amount']} | {'; '.join(r['flags'])}" for r in flagged)
        if flagged:
            ctx.need_review("Some expenses need a check")
        return Prepared(facts, f"Company: {inp.company_name}\nTotal: {facts['total']} {inp.currency}\nBy category: {facts['totals_by_category']}\n\nFLAGGED ROWS\n{text}", skip_ai=not flagged)

    def categorise(self, inp, rows, ctx):
        allowed = {norm(x.category): x.category for x in inp.limits} or {norm(g): g for g, _ in GUESS}
        todo = []
        for r in rows:
            given = r["category"]
            r["category_source"] = "given" if given else ""
            r["category"] = allowed.get(norm(given), given)
            if not given:
                hit = next((allowed[norm(c)] for c, rx in GUESS if norm(c) in allowed and re.search(rx, f"{r['vendor']} {r['description']}", re.I)), "")
                if hit:
                    r["category"], r["category_source"] = hit, "rule"
                else:
                    todo.append(r)
        for i in range(0, len(todo), 100):
            part = todo[i:i + 100]
            ans = ctx.ask(self.system(inp, ctx, self.CAT), "<input>\nALLOWED: " + "; ".join(allowed.values()) + "\n" + self.fence("\n".join(f"{r['row']} | {r['vendor']} | {r['description']}" for r in part)) + "\n</input>", Categories)
            by = {r["row"]: r for r in part}
            for c in ans.choices:
                if c.row in by and norm(c.category) in allowed:
                    by[c.row].update(category=allowed[norm(c.category)], category_source="AI")

    def audit(self, inp, rows, ctx):
        limits = {norm(x.category): x.per_expense for x in inp.limits}
        seen: dict = {}
        for r in rows:
            fl, v, when = [], parse_amount(r["amount"]), read_date(r["date"])
            r["currency"] = (r["currency"] or inp.currency).upper().replace("€", "EUR").replace("£", "GBP").replace("$", "USD")
            if v is None:
                fl.append("The amount is missing or not readable")
            elif ambiguous_amount(r["amount"]) and not r.get("from_photo"):
                fl.append(f"The amount {r['amount']} can be read in two ways")
            if v is not None and v < 0:
                fl.append("Negative amount: check if this is a refund")
            if r["currency"] != inp.currency:
                fl.append(f"Currency is {r['currency']}, so it is not in the total")
            if not when:
                fl.append("The date is missing or invalid")
            elif when > ctx.today:
                fl.append("The date is in the future")
            lim = limits.get(norm(r["category"]))
            if v is not None and r["currency"] == inp.currency and lim is not None and v > lim:
                fl.append(f"{v - lim:.2f} over the {r['category']} limit of {lim:.2f}")
            if not r["category"]:
                fl.append("No category")
            elif limits and lim is None:
                fl.append(f"No limit is set for {r['category']}")
            if v is not None and inp.receipt_required_from is not None and v >= inp.receipt_required_from and norm(r["receipt"]) not in YES:
                fl.append(f"No receipt, needed from {inp.receipt_required_from:.2f}")
            if v is not None and when:
                key = (when, norm(r["vendor"]), v, r["currency"])
                if key in seen:
                    o = seen[key]
                    same = norm(o["employee"]) == norm(r["employee"])
                    fl.append(f"Possible duplicate of {o['row']}" + ("" if same else ", by another person"))
                else:
                    seen[key] = r
            r["value"], r["flags"] = v, fl
            r["unclear"] = v is not None and ambiguous_amount(r["amount"]) and not r.get("from_photo")

    def check(self, inp, prep, out, ctx):
        ok = {r["row"] for r in prep.facts["rows"] if r["flags"]}
        numbered = {re.sub(r"\D", "", k): k for k in ok}
        by = {}
        for q in out.questions:
            row = q.row if q.row in ok else numbered.get(re.sub(r"\D", "", q.row)) if len(numbered) == len(ok) else None
            if row and q.question.strip():
                by.setdefault(row, q.question)
        out.questions = [Question(row=r["row"], question=by.get(r["row"]) or f"Could you help us with this expense at {r['vendor'] or 'an unknown shop'}? Our check says: {'; '.join(r['flags'])}.") for r in prep.facts["rows"] if r["flags"]]
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        o = [f"# Expense check: {inp.company_name}", f"**Total: {f['total']} {f['currency']}** in {f['row_count']} expenses, with {f['flag_count']} flag(s).", out.main_point if out else "Nothing needs a check.",
             "## By category\n\n" + table(["Category", "Total"], [[k, v] for k, v in f["totals_by_category"].items()]),
             "## To check\n\n" + table(["Row", "Employee", "Vendor", "Amount", "Reason"], [[r["row"], r["employee"], r["vendor"], r["amount_as_written"] if r["unclear"] or not r["value"] else r["value"], "; ".join(r["flags"])] for r in f["rows"] if r["flags"]])]
        if out:
            o.append("## Questions to send\n\n" + bullets(f"{q.row}: {q.question}" for q in out.questions))
        if f["rows_outside_total"]:
            o.append("Not in the total: " + ", ".join(f["rows_outside_total"]) + ".")
        return "\n\n".join(o)

    CSV = "date,employee,category,vendor,amount,receipt\n2026-12-01,Ana,Meals,Cafe Central,32.50,yes\n2026-12-01,Ana,Meals,Cafe Central,32.50,yes\n2026-12-02,Rui,,Bistro Um,55.00,yes\n2026-12-03,Rui,Hotel,Inn,140,no\n2026-12-04,Ana,,Zyx Lda,20,yes\n"

    @classmethod
    def example(cls):
        return dict(expenses=dict(filename="e.csv", content_base64=base64.b64encode(cls.CSV.encode()).decode()), company_name="Corner Cafe", limits=[dict(category="Meals", per_expense="40"), dict(category="Hotel", per_expense="150"), dict(category="Office", per_expense="100")], receipt_required_from="100")

    @classmethod
    def sample_output(cls, system, user, schema):
        if schema is Receipt:
            return dict(readable=True, vendor="Cafe Central", date="2026-12-05", total="12.40", currency="EUR")
        if schema is Categories:
            return dict(choices=[dict(row=r, category="Office") for r in re.findall(r"((?:CSV|Photo) \d+) \|", user)])
        return dict(main_point="A few expenses need a question.", questions=[dict(row=r, question="Could you tell us more about this expense?") for r in re.findall(r"((?:CSV|Photo) \d+) \|", user)])
