import pytest
from conftest import f, go, sample

from microagents.agents.a09_debt_collector import level, read_date


def warn(r, text):
    return any(text in w for w in r.warnings)


def test_01_limits_and_unsupported_numbers():
    s = sample("01")
    s["google_ads"][0]["headlines"][0] = "This headline is far too long for Google"
    s["meta_ads"][0]["primary_text"] = "Join 5000 happy customers"
    r = go("01", answer=s)
    assert warn(r, "The limit is 30") and warn(r, "5000") and "Unsupported numbers in the ads" in r.human_review.reasons


def test_01_only_the_requested_platform_and_all_fields_reach_the_ai():
    r = go("01", platform="Google Ads")
    assert r.result["meta_ads"] == [] and len(r.result["google_ads"]) == 5
    u = r._llm.calls[0]["user"]
    for v in ("Fietslab", "https://example.com", "6-month guarantee", "Parents who cycle", "More repair bookings", "Google Ads"):
        assert v in u


def test_01_rejects_private_address():
    assert go("01", website_url="http://127.0.0.1/admin").status == "rejected_input"


@pytest.mark.parametrize("n", [7, 14, 30])
def test_02_exact_number_of_days(n):
    r = go("02", days=n)
    assert [d["day"] for d in r.result["days"]] == list(range(1, n + 1))


def test_02_missing_days_are_asked_again_then_fail():
    plan = sample("02", schema=__import__("microagents.agents.a02_content_pulse", fromlist=["Plan"]).Plan)
    r = go("02", days=7, answer=[plan, {"days": []}])
    assert r.error is None and len(r.result["days"]) == 7
    assert go("02", days=7, answer=[plan, {"days": []}, {"days": []}]).error.code == "AI_OUTPUT_INVALID"


def test_02_trend_without_source_is_removed():
    from microagents.agents.a02_content_pulse import Plan
    p = {**sample("02", schema=Plan), "trends": ["A dance everybody does", "Repairs https://example.com/trends"]}
    r = go("02", days=7, answer=[p])
    assert r.result["trends"] == ["Repairs https://example.com/trends"] and warn(r, "without a source")


def test_03_invented_facts_links_and_missing_cta():
    s = sample("03")
    s["thread"][0], s["thread"][-1] = "87% of shops do this", "Visit https://evil.example/now"
    s["key_quotes"] = ["Most small shops lose time answering the same questions.", "This is not in the article at all."]
    r = go("03", answer=s)
    assert warn(r, "87") and warn(r, "Links that you did not supply") and warn(r, "CTA is missing from the end of the thread") and len(r.result["key_quotes"]) == 1


def test_03_needs_a_source_and_blocks_private_links():
    assert go("03", article_text="").status == "rejected_input"
    assert go("03", article_text="", article_url="http://localhost/a").error.code == "INVALID_INPUT"


def test_04_score_is_calculated():
    every = ["address", "phone", "opening_hours", "website", "photos", "description", "services_with_prices", "booking_link"]
    assert go("04", has=every, missing=[]).result["profile_score"] == 100 and go("04", has=[], missing=every).result["profile_score"] == 0
    r = go("04", has=[x for x in every if x != "address"], missing=[], business_type="Service area")
    assert r.result["profile_score"] == 100 and "address" not in r.result["missing_items"]


def test_04_no_reviews_means_no_themes():
    r = go("04", reviews=[])
    assert r.result["review_themes"] == [] and "No reviews were supplied" in r.report_markdown


def test_05_facts_need_quote_and_url():
    r = go("05")
    assert len(r.result["facts"]) == 1 and r.result["pain_point_status"] == ["supported", "hypothesis"]
    s = sample("05")
    s["facts"] = [dict(fact="x", quote="Tulp Dental will open two clinics in The Hague", url="https://other.example")]
    assert "No fact about the company could be verified" in go("05", answer=s).human_review.reasons


def test_05_no_results_and_wrong_company():
    assert go("05", results=[]).error.code == "NO_RESULTS"
    assert go("05", answer=sample("05", same_company="unsure")).status == "needs_review"


def test_05_message_limits():
    r = go("05", answer=sample("05", connection_request="x" * 301, first_message="word " * 130))
    assert warn(r, "301 characters") and warn(r, "130 words") and warn(r, "exact call to action")


def test_06_price_comes_from_the_input():
    r = go("06")
    assert r.result["price"] == "300 EUR" and r.result["date"] == "2026-12-24"
    r = go("06", price="")
    assert r.result["price"] == "To be confirmed" and "The price is still to be confirmed" in r.human_review.reasons


def test_06_invented_amount_and_guarantee():
    r = go("06", answer=sample("06", solution="For only €250 with a satisfaction guarantee."))
    assert warn(r, "250") and warn(r, "guarantee")


def test_06_internal_notes_are_separate():
    t = go("06").report_markdown
    assert t.index("Internal notes: do not send") > t.index("## Next steps")


def test_07_confidence_is_capped():
    assert {s["confidence"] for s in go("07").result["strategies"]} == {"Low"}
    hist = [dict(objection="Too expensive", response="Asked why", outcome="progressed")]
    s = sample("07")
    s["strategies"][0]["based_on_cases"] = [1, 9]
    r = go("07", sales_history=hist, answer=s)
    assert [x["confidence"] for x in r.result["strategies"]] == ["Medium", "Low", "Low"] and r.result["strategies"][0]["based_on_cases"] == [1]


def test_08_numbers_and_glossary():
    from microagents.agents.a08_translator import Part
    ok = go("08")
    assert not ok.warnings
    r = go("08", answer=sample("08", schema=Part, translation="Aviso: desligue a corrente antes de abrir a bomba. A pressão máxima é de 65 bar. Substitua o selo a cada 12 meses."))
    assert warn(r, "Missing: 6.5") and warn(r, "vedante") and "Numbers differ between the original and the translation" in r.human_review.reasons
    assert warn(go("08", answer=sample("08", schema=Part, translation="Aviso 6.5 12")), "much shorter")


def test_08_long_document_is_split_and_complete():
    text = "\n\n".join(f"Paragraph {i} " + "word " * 100 for i in range(60))

    def echo(system, user, schema):
        return dict(translation=user.split("DOCUMENT PART")[1].split("\n", 1)[1].rsplit("\n</input>", 1)[0], terms=[], ambiguities=[], industry_matches=True)

    from microagents.core.llm import MockProvider
    m = MockProvider()
    m.sample = echo
    r = go("08", text=text, llm=m)
    assert r.result["parts"] > 1 and r.usage.ai_calls == r.result["parts"] and "".join(r.result["translation"].split()) == "".join(text.split()) and not r.warnings


def test_08_needs_one_source():
    assert go("08", file=f("a.txt", "x" * 100)).status == "rejected_input" and go("08", text="").status == "rejected_input"


@pytest.mark.parametrize("d,want", [(1, "1"), (7, "1"), (8, "2"), (15, "2"), (16, "3"), (30, "3"), (31, "4")])
def test_09_levels(d, want):
    assert level(d).startswith(want)


@pytest.mark.parametrize("s,ok", [("2026-02-28", True), ("28/02/2026", True), ("1-2-2026", True), ("2026-02-30", False), ("31/13/2026", False), ("tomorrow", False), ("", False)])
def test_09_dates(s, ok):
    assert (read_date(s) is not None) is ok


HEAD = "invoice_number,customer_name,customer_email,due_date,amount,payment_status,disputed\n"


def test_09_every_reason():
    rows = ["A1,X,x@e.com,2026-12-01,100,unpaid,", "A2,X,x@e.com,2026-12-01,100,paid,", "A3,X,x@e.com,2027-01-01,100,unpaid,", "A4,X,x@e.com,2026-12-24,100,unpaid,", "A5,X,x@e.com,bad,100,unpaid,", "A6,X,x@e.com,2026-12-01,0,unpaid,",
            "A7,X,x@e.com,2026-12-01,100,maybe,", "A1,X,x@e.com,2026-12-01,100,unpaid,", "A8,X,x@e.com,2026-12-01,100,unpaid,yes", "A9,X,x@e.com,2026-12-01,1.250,unpaid,", "B1,X,x@e.com,2026-12-01,100,partially paid,", "B2,,x@e.com,2026-12-01,5,unpaid,"]
    r = go("09", invoices=f("i.csv", HEAD + "\n".join(rows)))
    assert [x["action"] for x in r.result["invoices"]] == ["remind", "skip", "skip", "skip", "check", "check", "check", "check", "check", "check", "check", "check"]
    assert r.result["overdue_totals"] == {"EUR": "100.00"} and len(r.result["emails"]) == 1


def test_09_nothing_due_costs_nothing():
    r = go("09", invoices=f("i.csv", HEAD + "A2,X,x@e.com,2026-12-01,100,paid,"))
    assert r.error is None and r.usage.ai_calls == 0 and "nothing" in r.report_markdown


def test_09_checks_the_email():
    bad = {"emails": [dict(invoice_number="INV-1", subject="Pay", body="Pay 99 euros or we go to court."), dict(invoice_number="ZZ", subject="x", body="y")]}
    r = go("09", answer=bad)
    assert warn(r, "invoice number is missing and the amount is missing or different and it mentions legal steps") and len(r.result["emails"]) == 1


def test_09_many_invoices_get_one_email_each():
    r = go("09", invoices=f("i.csv", HEAD + "\n".join(f"N{i},C{i},c@e.com,2026-12-01,{i + 1}.50,unpaid," for i in range(40))))
    assert len(r.result["emails"]) == 40 and r.usage.ai_calls == 3 and not [w for w in r.warnings if "Email for" in w]


def test_09_bad_files():
    assert go("09", invoices=f("i.csv", "a,b\n1,2")).error.code == "INVALID_FILE"
    assert go("09", company_email="nope").status == "rejected_input"


def test_10_severity_floor():
    r = go("10", review="My son has an allergy and went to hospital after this meal.")
    assert r.result["severity"] == "High" and r.result["serious_words"] and r.status == "needs_review"
    assert go("10").result["severity"] == "Medium"


def test_10_no_unauthorised_promises_or_contacts():
    s = sample("10", public_reply="We will give you a full refund. Write to boss@fake.example")
    r = go("10", answer=s)
    assert warn(r, "compensation") and warn(r, "boss@fake.example")
    assert not warn(go("10", answer=s, authorised_offer="Full refund", contact_channel="boss@fake.example"), "compensation")


def test_10_pattern_needs_a_real_quote():
    assert len(go("10").result["patterns"]) == 1 and go("10", previous_complaints=[]).result["patterns"] == []
