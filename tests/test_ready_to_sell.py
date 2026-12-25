"""Repairs of version 1.2.0: what a paying customer would notice. Seen in a real answer about a real cafe and in the harder trials."""
import copy
import json
from datetime import date
from pathlib import Path

import pytest

from conftest import f
from microagents.core.config import Settings
from microagents.core.labels import CELLS, LABELS, ROWS, translate
from microagents.core.llm import MockProvider
from microagents.registry import AGENTS

ROOT = Path(__file__).resolve().parents[1]


def go(i, change=None, **data):
    a = AGENTS[i]
    llm = MockProvider()
    if change:
        def answer(system, user, schema):
            out = copy.deepcopy(a.sample_output(system, user, schema))
            return change(out) or out
        llm.sample = answer
    else:
        llm.sample = a.sample_output
    return a().run({**a.example(), **data}, settings=Settings(mode="mock"), llm=llm, today=date(2026, 12, 26))


def said(r, text):
    return any(text in w for w in r.warnings)


@pytest.mark.parametrize("i", sorted(AGENTS))
def test_the_harder_trial_runs(i):
    data = json.loads((ROOT / "trials" / f"{i}.json").read_text(encoding="utf-8"))
    a = AGENTS[i]
    r = a().run(data, settings=Settings(mode="mock"), today=date(2026, 12, 26))
    assert r.error is None and r.report_markdown


def test_04_unknown_is_not_missing():
    r = go("04", has=["address"], missing=["phone"])
    assert r.result["missing_items"] == ["phone"] and "photos" in r.result["not_checked"] and r.result["profile_score"] is None
    assert "no score yet" in r.report_markdown and "Part of the profile was not checked" in r.human_review.reasons
    assert go("04", has=["phone"], missing=["phone"]).status == "rejected_input"


def test_04_description_is_ready_and_checked():
    assert "Profile description, ready to paste" in go("04").report_markdown
    r = go("04", lambda o: o.update(profile_description="Since 1987. See https://x.example " + "a" * 750))
    assert said(r, "Google allows 750") and said(r, "a link or an email") and said(r, "1987")


def test_04_same_search_in_another_order():
    r = go("04", lambda o: o.update(keywords=["pizza in The Hague", "The Hague pizza"] + [f"x{i}y" for i in range(8)]))
    assert said(r, "pizza in The Hague / The Hague pizza")


def test_01_pages_that_were_only_read_stay_out_of_the_report():
    r = go("01")
    assert r.result["sources"] and "example.com/cargo" not in r.report_markdown and said(r, "same headline")


def test_02_notes_do_not_belong_in_a_script():
    assert "A script contains notes that must not be said on camera" in go("02", lambda o: [d.update(script="If you have an approved repair moment, show it.") for d in o.get("days", [])] and None).human_review.reasons


def test_05_lists_only_pages_that_are_used():
    assert "https://example.com/tulp" in go("05").report_markdown.split("## Sources")[1]
    assert "none could be confirmed" in go("05", lambda o: o.update(same_company="no")).report_markdown


@pytest.mark.parametrize("price,want", [("300", "300 EUR"), ("1.250,50", "1.250,50 EUR"), ("300 euros + VAT", "300 euros + VAT"), ("From 300", "From 300")])
def test_06_price_reads_well(price, want):
    assert go("06", price=price).result["price"] == want


def test_06_client_never_reads_our_doubts():
    assert "Internal remarks in the part for the client" in go("06", lambda o: o.update(solution="Google setup was not requested in the briefing.")).human_review.reasons


def test_07_follow_up_is_a_new_question():
    assert said(go("07", lambda o: o.update(follow_up_question="What would you compare it with?")), "repeats one of the replies")


def test_10_asks_for_a_public_contact():
    assert said(go("10"), "No public contact") and not said(go("10", contact_channel="a@example.com"), "No public contact")


def test_13_unknown_is_not_a_contradiction():
    c = [dict(criterion="timeline", quote="before the end of the month", explanation="x")]
    assert go("13", lambda o: o.update(contradictions=c)).result["contradictions"] == []
    r = go("13", lambda o: o.update(contradictions=c), timeline="later")
    assert len(r.result["contradictions"]) == 1 and r.status == "needs_review"


CSV = "invoice_number;customer_name;customer_email;due_date;amount;payment_status\n"


def test_09_repeated_disputed_and_unclear_invoices():
    r = go("09", invoices=f("i.csv", CSV + "A;X;x@example.com;2026-12-01;50;unpaid\nA;X;x@example.com;2026-12-01;50;unpaid\nB;Y;y@example.com;2026-12-01;1.250;unpaid\nC;Z;z@example.com;2026-12-01;10;disputed\n"))
    assert "- Level: 3 Firm" in r.report_markdown and "1.250 EUR" in r.report_markdown and "The customer disputes this invoice" in r.report_markdown


def test_09_never_reminds_when_another_row_says_paid():
    r = go("09", invoices=f("i.csv", CSV + "A;X;x@example.com;2026-12-01;50;unpaid\nA;X;x@example.com;2026-12-01;50;paid\n"))
    assert [x["action"] for x in r.result["invoices"]] == ["check", "skip"] and r.usage.ai_calls == 0


def test_18_unclear_amount_is_not_in_the_total():
    r = go("18", expenses=f("e.csv", "date,employee,category,vendor,amount,receipt\n2026-12-01,Ana,Meals,Cafe,10,yes\n2026-12-01,Ana,Office,Staples,1.200,yes\n"))
    assert r.result["total"] == "10.00" and r.result["rows_outside_total"] == ["CSV 3"]


def test_empty_lists_say_none():
    assert "## Contradictions\n\nNone." in go("13").report_markdown


@pytest.mark.parametrize("raw", [ROWS, CELLS])
def test_every_label_has_two_translations(raw):
    lines = raw.strip().splitlines()
    assert all(len(x.split("|")) == 3 and all(x.split("|")) for x in lines) and len({x.split("|")[0] for x in lines}) == len(lines)


@pytest.mark.parametrize("i", sorted(AGENTS))
@pytest.mark.parametrize("lang", ["Portuguese", "Dutch"])
def test_titles_follow_the_language(i, lang):
    en, other = go(i).report_markdown, go(i, language=lang).report_markdown
    titles = [x.lstrip("# ") for x in en.splitlines() if x.startswith("## ")]
    same = {k for k, v in LABELS.items() if v[lang == "Dutch"] == k}
    left = [t for t in titles if f"# {t}" in other.splitlines() or f"## {t}" in other.splitlines()]
    assert not [t for t in left if t in LABELS and t not in same], left
    assert not [t for t in titles if t not in LABELS and t in left and not t[0].isdigit()], left  # numbered titles are written by the AI


def test_labels_never_change_text_from_the_ai():
    text = "A message about Risks and Tasks.\n\n- We ask: what is the Total?\n\nHello Yes | No"
    assert translate(text, "Portuguese") == text and translate("## Risks", "French") == "## Risks"


def test_titles_inside_a_translation_or_answer():
    assert translate("## Terms\n\nTo be agreed", "Portuguese") == "## Condições\n\nA combinar"


def test_08_the_document_is_never_touched():
    r = go("08", lambda o: o.update(translation="Total: 5\n\n## Risks\n\nWarning: 6.5 bar, 12 months"), language="Portuguese")
    assert "Total: 5\n\n## Risks" in r.report_markdown and "## Lista de termos" in r.report_markdown
