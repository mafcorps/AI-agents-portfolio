import re
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ..core.contract import Agent, AgentInput, Prepared
from ..core.text import bullets, money, words

DEFECT = re.compile(r"\b(broken|broke|damaged|defect\w*|faulty|doesn'?t work|does not work|not working|stopped working|wrong (item|product)|missing part\w*|partid[oa]|estragad\w+|avariad\w+|danificad\w+|com defeito|n[aã]o funciona|errad[oa]|kapot|beschadigd|werkt niet|verkeerde?|roto|defectuos\w+|no funciona|kaputt|defekt|funktioniert nicht|cass[eé]|d[eé]fectueux)\b", re.I)
SAFETY = re.compile(r"\b(injur\w+|burn\w*|fire|smoke|shock|hospital|allerg\w+|exploded|feri\w+|queim\w+|fogo|fumo|choque|rook|gewond)\b", re.I)
LEGAL = re.compile(r"\b(lawyer|consumer (authority|rights)|chargeback|court|sue|advogad\w+|deco|livro de reclama\w+|tribunal|advocaat|consumentenbond)\b", re.I)

STOP = re.compile(r"\b(stop using|do not use|don.t use|n[aã]o (use|utilize|volte)|deixe de|pare de|niet (meer |verder )?(gebruik\w*|te gebruiken)|gebruik .{0,40}niet|stop met|no (use|utilice)|n.utilisez|nicht (mehr |weiter )?(benutzen|verwenden))\b", re.I)


class Input(AgentInput):
    shop_name: str = Field(min_length=2, max_length=200)
    order_number: str = Field(min_length=1, max_length=100)
    customer_first_name: str = Field("", max_length=100)
    item: str = Field(min_length=2, max_length=500)
    delivery_date: date
    request_date: date
    return_window_days: Annotated[int, Field(ge=0, le=365)]
    item_condition: Literal["unused", "opened", "used", "unknown"] = "unknown"
    reason: Literal["changed_mind", "wrong_size", "faulty", "wrong_item", "other"] = "changed_mind"
    final_sale: bool = False
    distance_sale_to_eu_consumer: bool = Field(True, description="Bought online or by phone by a consumer in the EU")
    withdrawal_exception: Literal["none", "custom_made", "sealed_hygiene_opened", "perishable", "digital_started"] = "none"
    return_address: str = Field(min_length=5, max_length=1000)
    who_pays_return: Literal["customer", "shop", "not_set"] = "not_set"
    customer_message: str = Field("", max_length=8000)
    previous_requests: list[str] = Field([], max_length=5000, description="Order and item keys already handled")


class Output(BaseModel):
    reply: str
    team_notes: list[str]
    contradictions: list[str]


class ReturnsAssistant(Agent):
    id, name, tagline = "20", "Returns Assistant", "Applies the return policy and EU rules, and drafts the reply. It never refunds"
    Input, Output = Input, Output
    instructions = """
You write the reply to a return request. The decision was made by fixed rules and is final.
- ELIGIBLE: confirm that the item can come back and say that the instructions follow below. Do not write the address: the system adds it.
- NEEDS_REVIEW: thank the customer and say a colleague will look at it. Do not say yes or no.
- NOT_ELIGIBLE: explain the reason kindly and invite the customer to reply if something was missed. Never say or suggest that they have no legal rights.
- When the reasons mention a safety problem, the reply also asks the customer to stop using the item, to unplug it if it has a plug, and to keep it.
- Never promise a refund, an amount, a replacement or a date.
- At most 110 words. List contradictions between the form and the customer message."""

    @staticmethod
    def decide(inp) -> tuple[str, list[str], int]:
        days = (inp.request_date - inp.delivery_date).days
        key = f"{inp.order_number}|{inp.item}".lower()
        msg = inp.customer_message
        if days < 0:
            return "NEEDS_REVIEW", ["The request date is before the delivery date."], days
        if key in (p.lower() for p in inp.previous_requests):
            return "NEEDS_REVIEW", ["This item was already requested before."], days
        if SAFETY.search(msg):
            return "NEEDS_REVIEW", ["The message mentions a safety problem. Handle it today."], days
        if LEGAL.search(msg):
            return "NEEDS_REVIEW", ["The message mentions legal steps or a consumer authority."], days
        if inp.reason in ("faulty", "wrong_item") or DEFECT.search(msg):
            return "NEEDS_REVIEW", ["The item may be faulty or wrong. In the EU the legal guarantee is at least 2 years, also after the return window."], days
        withdrawal = inp.distance_sale_to_eu_consumer and inp.withdrawal_exception == "none" and days <= 14
        problems = []
        if days > inp.return_window_days:
            problems.append(f"The request came {days} days after delivery. The shop accepts {inp.return_window_days} days.")
        if inp.final_sale:
            problems.append("The item was sold as final sale.")
        if inp.item_condition == "used":
            problems.append("The item was used.")
        if inp.withdrawal_exception != "none":
            problems.append(f"Exception: {inp.withdrawal_exception.replace('_', ' ')}.")
        if withdrawal and problems:
            return "NEEDS_REVIEW", problems + ["The request is inside the 14 days in which an EU consumer can usually withdraw from a distance sale, whatever the shop policy says."], days
        if problems:
            return "NOT_ELIGIBLE", problems, days
        if inp.item_condition == "unknown":
            return "NEEDS_REVIEW", ["The condition of the item is unknown."], days
        return "ELIGIBLE", [f"The request came {days} days after delivery, inside the {inp.return_window_days} days of the shop."], days

    def prepare(self, inp, ctx):
        decision, reasons, days = self.decide(inp)
        if decision != "ELIGIBLE":
            ctx.need_review(reasons[-1])
        ship = None
        if decision == "ELIGIBLE":
            ship = {"reference": f"RETURN-{inp.order_number}", "to": inp.return_address, "item": inp.item, "paid_by": inp.who_pays_return, "label_created": False}
            if inp.who_pays_return == "not_set":
                ctx.warn("Say who pays for the return. In the EU the customer pays only if you told them before the purchase.")
        info = self.lines(shop=inp.shop_name, customer=inp.customer_first_name, order=inp.order_number, item=inp.item, reason=inp.reason, condition=inp.item_condition, DECISION=decision, reasons=" ".join(reasons))
        return Prepared({"decision": decision, "reasons": reasons, "days_since_delivery": days, "refund_authorised": False, "return_shipment": ship}, f"{info}\n\nCUSTOMER MESSAGE\n{inp.customer_message or 'None'}")

    def check(self, inp, prep, out, ctx):
        d, r = prep.facts["decision"], out.reply
        promises = re.search(r"\b(refund\w*|reembols\w+|terugbetal\w+|erstatt\w+|rembours\w+|money back)\b", r, re.I)
        if promises or money(r):
            ctx.warn("The reply mentions a refund or an amount. Nobody authorised one.")
            ctx.need_review("The reply may promise a refund")
        if d == "NOT_ELIGIBLE" and re.search(r"\b(no (legal )?rights?|sem direito|geen recht\w*)\b", r, re.I):
            ctx.warn("The reply talks about legal rights. Remove that sentence.")
            ctx.need_review("The reply talks about legal rights")
        if any("safety" in x for x in prep.facts["reasons"]) and not STOP.search(r):
            ctx.warn("The reply does not ask the customer to stop using the item. Add that sentence.")
            ctx.need_review("The reply misses the safety advice")
        if words(r) > 120:
            ctx.warn("The reply is longer than 110 words.")
        if out.contradictions:
            ctx.need_review("The form and the customer message do not match")
        if d == "ELIGIBLE":
            out.reply += f"\n\n{inp.return_address}\n\nRETURN-{inp.order_number}"
        return out

    def report(self, inp, prep, out):
        f = prep.facts
        o = [f"# Return {inp.order_number}: {f['decision'].replace('_', ' ').lower()}", bullets(f["reasons"]), f"## Reply to the customer\n\n{out.reply}", "## For the team\n\n" + bullets(out.team_notes), "## Contradictions\n\n" + bullets(out.contradictions)]
        if f["return_shipment"]:
            s = f["return_shipment"]
            o.append(f"## Return slip\n\n- Reference: {s['reference']}\n- Item: {s['item']}\n- Send to: {s['to']}\n- Paid by: {s['paid_by'].replace('_', ' ')}\n\nThis is not a postage label.")
        return "\n\n".join(o + ["No refund was made or authorised."])

    @classmethod
    def example(cls):
        return dict(shop_name="Corner Shop", order_number="A1", customer_first_name="Alex", item="Jacket", delivery_date="2026-12-10", request_date="2026-12-20", return_window_days=30, item_condition="unused", reason="wrong_size", return_address="Street 1, The Hague")

    @classmethod
    def sample_output(cls, system, user, schema):
        return dict(reply="Hi Alex, thank you for your message. We have looked at your request.", team_notes=["Check the item when it arrives"], contradictions=[])
