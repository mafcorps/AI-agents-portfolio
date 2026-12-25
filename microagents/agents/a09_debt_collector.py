import re
from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, FileInput, Prepared
from ..core.errors import AgentError
from ..core.files import need_columns, read_csv
from ..core.text import EMAIL, ambiguous_amount, norm, parse_amount, say_date, say_money, table

COLS = {"invoice_number": ("invoice_number", "invoice", "number", "fatura", "numero"), "customer_name": ("customer_name", "customer", "client", "cliente"), "customer_email": ("customer_email", "email"),
        "invoice_date": ("invoice_date", "data_fatura"), "due_date": ("due_date", "vencimento", "data_vencimento"), "amount": ("amount", "total", "valor"), "currency": ("currency", "moeda"),
        "payment_status": ("payment_status", "status", "estado"), "disputed": ("disputed", "em_disputa")}
PAID = {"paid", "settled", "complete", "completed", "pago", "paga"}
VOID = {"cancelled", "canceled", "void", "refunded", "anulada", "cancelada"}
OPEN = {"unpaid", "overdue", "open", "outstanding", "pending", "due", "partially paid", "por pagar", "em aberto", "vencida"}
THREATS = re.compile(r"\b(court|lawsuit|legal action|lawyer|attorney|bailiff|collection agency|debt collectors?|police|credit (score|rating)|late fees?|interest charge|tribunal|advogado|penhora|juros|multa|rechtbank|incasso|deurwaarder|abogado|embargo|gericht|anwalt|inkasso|huissier|avocat)\b", re.I)


def read_date(s: str) -> date | None:
    s = (s or "").strip()
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        y, mo, d = map(int, m.groups())
    else:
        m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", s)  # day first
        if not m:
            return None
        d, mo, y = map(int, m.groups())
    try:
        return date(y, mo, d)
    except ValueError:
        return None


LATE = {"English": "{} days overdue", "Portuguese": "{} dias de atraso", "Spanish": "{} días de retraso", "French": "{} jours de retard", "German": "{} Tage überfällig", "Dutch": "{} dagen te laat"}


def late(days: int, language: str) -> str:
    text = LATE[language].format(days)
    return text if days != 1 else text.replace("days", "day").replace("dias", "dia").replace("días", "día").replace("jours", "jour").replace("Tage", "Tag").replace("dagen", "dag")


def level(days: int) -> str:
    return "1 Friendly" if days <= 7 else "2 Professional" if days <= 15 else "3 Firm" if days <= 30 else "4 Urgent"


DISPUTED = {"disputed", "in dispute", "em disputa", "contestada", "contestado", "betwist"}


class Input(AgentInput):
    invoices: FileInput = Field(description="CSV with invoice_number, customer_name, customer_email, due_date, amount, payment_status")
    company_name: str = Field(min_length=2, max_length=200)
    company_email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=200)
    currency: Literal["EUR", "USD", "GBP", "AED"] = "EUR"
    payment_instructions: str = Field("", max_length=1000, description="Added to each email exactly as written")
    additional_instructions: str = Field("", max_length=2000)
    max_emails: int = Field(100, ge=1, le=300)


class Email(BaseModel):
    invoice_number: str
    subject: str
    body: str


class Output(BaseModel):
    emails: list[Email]


class DebtCollector(Agent):
    id, name, tagline = "09", "The Polite Debt Collector", "Finds overdue invoices and drafts a fitting reminder for each"
    Input, Output = Input, Output
    always_review = "Check your bank account before sending: a payment may have arrived after this list was made"
    instructions = """
You write polite payment reminders, one for every invoice listed.
- Each body states the invoice number, the amount with currency, the due date and the days overdue exactly as listed.
- Level 1: friendly, it may be an oversight. Level 2: clear and professional. Level 3: firm and short. Level 4: urgent and still respectful.
- Never mention courts, lawyers, collection agencies, fees, interest, credit records or earlier reminders.
- Do not write bank details or links. The system adds the payment instructions.
- Always invite the customer to reply if they already paid or disagree.
- Sign with the company name and its email."""
    BATCH = 15

    def prepare(self, inp, ctx):
        rows = read_csv(inp.invoices.data, COLS)
        need_columns(rows, "invoice_number", "customer_name", "due_date", "amount", "payment_status")
        out, seen = [], {}
        for r in rows:
            st, due, amt = norm(r["payment_status"]).replace("_", " "), read_date(r["due_date"]), parse_amount(r["amount"])
            cur = (r.get("currency") or inp.currency).upper()
            days = (ctx.today - due).days if due else 0
            num = r["invoice_number"]
            if st in PAID:
                action, why = "skip", "Already paid"
            elif st in VOID:
                action, why = "skip", "Cancelled or refunded"
            elif st in DISPUTED or norm(r.get("disputed", "")) in ("yes", "true", "1", "sim", "ja"):
                action, why = "check", "The customer disputes this invoice"
            elif st not in OPEN:
                action, why = "check", f"Unknown payment status: {r['payment_status'] or 'empty'}"
            elif not num or not r["customer_name"]:
                action, why = "check", "Invoice number or customer is missing"
            elif num in seen:
                action, why = "check", f"Same invoice number as row {seen[num]}"
            elif due is None:
                action, why = "check", "Due date is missing or invalid"
            elif amt is None or amt <= 0:
                action, why = "check", "Amount is missing or invalid"
            elif ambiguous_amount(r["amount"]):
                action, why = "check", f"Amount {r['amount']} can be read in two ways"
            elif days <= 0:
                action, why = "skip", "Not overdue yet"
            elif st == "partially paid":
                action, why = "check", "Partly paid: confirm the amount that is still open"
            else:
                action, why = "remind", f"{days} days overdue"
            seen.setdefault(num, r["_row"])
            out.append(dict(row=r["_row"], invoice_number=num, customer=r["customer_name"], email=r.get("customer_email", ""), amount=f"{amt:.2f}" if amt is not None and not ambiguous_amount(r["amount"]) else r["amount"], currency=cur, due_date=due.isoformat() if due else r["due_date"],
                            days_overdue=max(days, 0), level=level(days) if action == "remind" else "", action=action, reason=why))
        closed = {o["invoice_number"] for o in out if o["reason"] in ("Already paid", "Cancelled or refunded", "The customer disputes this invoice")}
        for o in out:
            if o["action"] == "remind" and o["invoice_number"] in closed:
                o.update(action="check", reason="Another row says this invoice is paid, cancelled or disputed", level="")
        due_now = [o for o in out if o["action"] == "remind"]
        totals: dict = {}
        for o in due_now:
            totals[o["currency"]] = totals.get(o["currency"], Decimal(0)) + Decimal(o["amount"])
            if not EMAIL.fullmatch(o["email"]):
                ctx.warn(f"Invoice {o['invoice_number']} has no valid customer email.")
        if len(due_now) > inp.max_emails:
            raise AgentError("INVALID_INPUT", f"{len(due_now)} reminders are needed. The limit is {inp.max_emails}. Split the file or raise max_emails.")
        if any(o["action"] == "check" for o in out):
            ctx.need_review("Some invoices need a decision before a reminder")
        return Prepared({"invoices": out, "overdue_totals": {k: f"{v:.2f}" for k, v in totals.items()}}, "\n".join([inp.additional_instructions] + [f"{o['invoice_number']} {o['customer']}" for o in out]), skip_ai=not due_now)

    def generate(self, inp, prep, ctx):
        todo = [o for o in prep.facts["invoices"] if o["action"] == "remind"]
        got: dict[str, Email] = {}
        for i in range(0, len(todo), self.BATCH):
            batch = todo[i:i + self.BATCH]
            rows = "\n".join(f"- Invoice {o['invoice_number']} | {o['customer']} | {say_money(o['amount'], o['currency'], inp.language)} | due {say_date(o['due_date'], inp.language)} | {late(o['days_overdue'], inp.language)} | level {o['level']}" for o in batch)
            info = self.lines(company=inp.company_name, company_email=inp.company_email, requests=inp.additional_instructions)
            ans = ctx.ask(self.system(inp, ctx), f"<input>\n{self.fence(info)}\n\nINVOICES\n{self.fence(rows)}\n</input>", Output)
            wanted = {o["invoice_number"] for o in batch}
            got.update({e.invoice_number: e for e in ans.emails if e.invoice_number in wanted})
        return Output(emails=[got[o["invoice_number"]] for o in todo if o["invoice_number"] in got])

    def check(self, inp, prep, out, ctx):
        by = {o["invoice_number"]: o for o in prep.facts["invoices"] if o["action"] == "remind"}
        missing = set(by) - {e.invoice_number for e in out.emails}
        if missing:
            ctx.warn(f"No email was written for: {', '.join(sorted(missing))}.")
            ctx.need_review("Some reminders are missing")
        for e in out.emails:
            o = by[e.invoice_number]
            problems = []
            if e.invoice_number not in e.subject + e.body:
                problems.append("the invoice number is missing")
            if Decimal(o["amount"]) not in {parse_amount(x) for x in re.findall(r"\d[\d.,]*\d|\d", e.body)}:
                problems.append("the amount is missing or different")
            if THREATS.search(e.body):
                problems.append("it mentions legal steps or fees")
            if problems:
                ctx.warn(f"Email for {e.invoice_number}: {' and '.join(problems)}.")
                ctx.need_review("An email failed the automatic checks")
            if inp.payment_instructions:
                e.body += f"\n\n{inp.payment_instructions}"
        return out

    def report(self, inp, prep, out):
        inv = prep.facts["invoices"]
        o = [f"# Payment reminders: {inp.company_name}", "**Overdue:** " + (", ".join(f"{v} {k}" for k, v in prep.facts["overdue_totals"].items()) or "nothing"),
             "## Invoices\n\n" + table(["Invoice", "Customer", "Amount", "Due", "Action", "Reason"], [[x["invoice_number"], x["customer"], f"{x['amount']} {x['currency']}", x["due_date"], x["action"], x["reason"]] for x in inv])]
        by = {x["invoice_number"]: x for x in inv if x["action"] == "remind"}
        for e in out.emails if out else []:
            o.append(f"## Draft for {e.invoice_number}\n\n- To: {by[e.invoice_number]['email'] or 'missing'}\n- Subject: {e.subject}\n- Level: {by[e.invoice_number]['level']}\n\n{e.body}")
        return "\n\n".join(o)

    CSV = "invoice_number,customer_name,customer_email,invoice_date,due_date,amount,payment_status\nINV-1,Alfa,a@example.com,2025-01-01,2025-02-01,\"1.250,00\",unpaid\nINV-2,Beta,b@example.com,2025-01-01,2025-02-01,80,paid\n"

    @classmethod
    def example(cls):
        import base64
        return dict(invoices=dict(filename="invoices.csv", content_base64=base64.b64encode(cls.CSV.encode()).decode()), company_name="Storefront Studio", company_email="hello@example.com", currency="EUR")

    @classmethod
    def sample_output(cls, system, user, schema):
        rows = re.findall(r"- Invoice (\S+) \| (.+?) \| (\S+) (\S+) \| due (\S+) \| (\d+)", user)
        return dict(emails=[dict(invoice_number=n, subject=f"Invoice {n}", body=f"Hello {c},\n\nInvoice {n} for {a} {k} was due on {d}, {x} days ago. If you already paid, please tell us.") for n, c, a, k, d, x in rows])
