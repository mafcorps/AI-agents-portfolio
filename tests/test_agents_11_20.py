from datetime import date

import pytest
from conftest import f, go, pdf, sample

from microagents.agents.a11_clip_finder import segments
from microagents.agents.a14_cv_screener import redact
from microagents.agents.a15_meeting_facilitator import resolve_deadline
from microagents.agents.a16_contract_auditor import ContractAuditor, locate, page_groups
from microagents.agents.a17_onboarding import workdays


def warn(r, text):
    return any(text in w for w in r.warnings)


def test_11_formats():
    srt = "1\n00:00:01,000 --> 00:00:04,000\nHello there\n\n2\n00:00:05,500 --> 00:00:09,000\nSecond line\n"
    s = segments(srt)
    assert [(x["start"], x["end"], x["text"]) for x in s] == [(1, 4, "Hello there"), (5, 9, "Second line")]
    s = segments("[1:02:03] Hi\n[1:02:10] Bye now")
    assert (s[0]["start"], s[0]["end"], s[0]["text"]) == (3723, 3730, "Hi")
    assert segments("We open at 9:30 every day") == []


def test_11_times_come_from_the_transcript():
    r = go("11")
    t = r.result["timing"]
    assert [(x["start"], x["end"]) for x in t] == [("00:00:00", "00:00:24"), ("00:00:56", "00:01:28")] and warn(r, "removed")


def test_11_without_times_never_invents_them():
    text = " ".join(f"Sentence {i} explains one small thing about running a cafe and saving money every single week." for i in range(24))
    r = go("11", transcript=text)
    assert r.result["has_times"] is False and all(x["start"] is None and x["seconds_are_estimated"] for x in r.result["timing"])


def test_11_input_rules():
    assert go("11", transcript="").status == "rejected_input" and go("11", min_seconds=60, max_seconds=60).status == "rejected_input"
    assert go("11", transcript="too short", run_mode="real").error.code == "INVALID_INPUT"


RES = lambda text, d="2026-12-15": [{"title": "T", "url": "https://n.example/1", "date": d, "content": text}]


def sig(kind, quote, rel=3):
    return dict(signals=[dict(company="Acme", kind=kind, what_happened="x", quote=quote, url="https://n.example/1", link_to_product="y", relevance=rel, contact_role="Manager")], first_message="Hello", ambiguities=[])


@pytest.mark.parametrize("kind", ["funding", "general_growth", "new_location", "leadership_change"])
def test_12_growth_is_never_buying_intent(kind):
    r = go("12", results=RES("Acme raised ten million euros this week"), answer=sig(kind, "Acme raised ten million euros"))
    s = r.result["scored_signals"][0]
    assert s["intent"] == "Low" and not s["direct_intent"] and r.result["verdict"] == "Only general news, no buying intent" and r.result["first_message"] == ""


def test_12_direct_request_is_high_and_needs_proof():
    r = go("12")
    assert r.result["scored_signals"][0]["intent"] == "High" and len(r.result["scored_signals"]) == 2 and "Ghost" not in r.model_dump_json()
    r = go("12", results=RES("Acme is looking for a supplier of phones"), answer=sig("asks_for_supplier", "Acme desperately needs a new supplier"))
    assert r.result["scored_signals"] == [] and r.result["verdict"] == "No signal found"


def test_12_old_news_scores_less_and_known_signals_are_skipped():
    q = "Acme is looking for a supplier of phones"
    new, old = (go("12", results=RES(q, d), answer=sig("asks_for_supplier", q)).result["scored_signals"][0] for d in ("2026-12-15", "2026-01-15"))
    assert new["score"] > old["score"] and new["id"] == old["id"]
    r = go("12", results=RES(q), answer=sig("asks_for_supplier", q), known_signal_ids=[new["id"]])
    assert r.result["scored_signals"] == [] and warn(r, "already known")


def test_12_no_results_costs_no_ai():
    r = go("12", results=[])
    assert r.error is None and r.usage.ai_calls == 0


def test_13_same_answers_same_score():
    best = dict(budget="above_minimum", timeline="within_1_month", role="decision_maker", fit="strong")
    none = sample("13", readings=[])
    r = go("13", answer=none, **best)
    assert (r.result["score"], r.result["tier"]) == (100, "Hot")
    r = go("13", answer=none, budget="unknown", timeline="unknown", role="unknown", fit="weak")
    assert (r.result["score"], r.result["tier"]) == (20, "Cold")


def test_13_reads_only_with_proof_and_never_overwrites():
    r = go("13", answer=sample("13", readings=[dict(criterion="role", value="decision_maker", quote="I am the director"), dict(criterion="fit", value="weak", quote="I own a cafe")]))
    assert r.result["answers"]["role"] == "unknown" and r.result["answers"]["fit"] == "strong"


def test_13_weights_and_spam():
    assert go("13", weights=dict(budget=50, timeline=50, role=50, fit=50)).status == "rejected_input"
    assert "This looks like spam" in go("13", contact_email="nope", message="Buy backlinks http://a.co http://b.co http://c.co").human_review.reasons


def test_14_redacts_personal_details():
    t = redact("Ana\nDate of birth: 1 Jan 1990\nNationality: Dutch\nana@example.com +31 6 1234 5678\nWorked 2019-2023, managed 12 people\nhttps://linkedin.com/in/ana")
    assert not any(x in t for x in ("1990", "Nationality", "ana@", "1234", "linkedin")) and "2019-2023" in t and "managed 12 people" in t


def test_14_ranking_needs_proof_and_never_rejects():
    r = go("14")
    a, b = r.result["candidates"]
    assert (a["candidate"], a["evidence_score"], a["position"]) == ("Candidate 1", 100, 1) and b["evidence_score"] == 0 and b["position"] == 2 and not b["look_at_first"]
    assert "Date of birth" not in r._llm.calls[0]["user"] and "reject" not in " ".join(str(c) for c in r.result["candidates"]).lower()
    assert r.status == "needs_review"


def test_14_ties_share_a_position():
    cv = "Receptionist at Hotel Example. Speaks Dutch and English. Uses Excel every day."
    r = go("14", cvs=[f(f"{i}.txt", cv) for i in range(4)], shortlist_size=2)
    assert {c["position"] for c in r.result["candidates"]} == {1} and all(c["look_at_first"] for c in r.result["candidates"]) and warn(r, "tied")


def test_14_discriminating_requirement_is_refused():
    for bad in ("Young person", "Male", "Native speaker of Dutch", "Not pregnant"):
        assert go("14", must_have=[bad]).error.code == "INVALID_INPUT"


def test_14_unreadable_cv_is_reported_not_dropped():
    cv = "Receptionist at Hotel Example. Speaks Dutch and English. Uses Excel every day. " * 2
    r = go("14", cvs=[f("ok.pdf", pdf(cv)), f("scan.pdf", pdf(""))])
    assert r.result["unreadable"][0]["file"] == "scan.pdf" and "scan.pdf" in r.report_markdown
    assert go("14", cvs=[f("scan.pdf", pdf(""))]).error.code == "INVALID_FILE"


def test_14_thirty_cvs():
    r = go("14", cvs=[f(f"{i}.txt", f"Person {i}. Speaks Dutch and English. Uses Excel every day.") for i in range(30)])
    assert len(r.result["candidates"]) == 30 and r.usage.ai_calls == 30


WED = date(2026, 12, 23)


@pytest.mark.parametrize("p,want", [("by Friday", "2026-12-25"), ("on Wednesday", "2026-12-30"), ("tomorrow", "2026-12-24"), ("in two weeks", None), ("in 2 weeks", "2027-01-06"), ("next Friday", None), ("Monday or Tuesday", None), ("5 January", "2027-01-05"), ("January 5th", "2027-01-05"),
                                    ("2027-02-01", "2027-02-01"), ("30 February", None), ("soon", None), ("até sexta-feira", "2026-12-25"), ("amanhã", "2026-12-24"), ("5 de janeiro", "2027-01-05"), ("the day after tomorrow", "2026-12-25"), ("this week", None)])
def test_15_deadlines(p, want):
    got = resolve_deadline(p, WED)
    assert (got.isoformat() if got else None) == want


def test_15_decisions_owners_and_dates():
    r = go("15")
    a, b = r.result["action_items"]
    assert (a["owner"], a["deadline"]) == ("Rui Costa", "2026-12-25") and (b["owner"], b["deadline"]) == ("To be confirmed", "To be confirmed")
    assert len(r.result["decisions"]) == 1 and "Open on Sundays" in r.result["proposals_not_decided"]


def test_15_same_first_name_is_not_guessed():
    r = go("15", participants=["Rui Costa", "Rui Alves"])
    assert r.result["action_items"][0]["owner"] == "To be confirmed"


def test_15_task_without_proof_is_removed():
    r = go("15", answer=sample("15", tasks=[dict(task="Buy a boat", owner="Rui", deadline_words="", quote="Rui will buy a boat for us")]))
    assert r.result["action_items"] == [] and warn(r, "without proof")


def test_16_pages_and_invented_clause():
    t = ContractAuditor.TEXT
    r = go("16", contract_text="", contract=f("c.pdf", pdf(t[:t.index("90 days")], t[t.index("90 days"):])))
    assert len(r.result["risks"]) == 2 and r.result["risks"][0]["risk"] == "High" and all(p in (1, 2) for p in r.result["risk_pages"]) and "waives all rights" not in r.model_dump_json()
    assert "Confidentiality" in r.result["topics_not_mentioned"] and "Automatic renewal" not in r.result["topics_not_mentioned"]


def test_16_quote_over_a_page_break():
    assert locate("cancelled in writing ninety days before", ["is cancelled in writing", "ninety days before the end"]) == 1 and locate("not there at all", ["x"]) is None


def test_16_long_contract_covers_every_page():
    g = page_groups(["x" * 500] * 40, 2000)
    assert {n for part in g for n, _ in part} == set(range(1, 41)) and all(sum(len(t) for _, t in part) <= 2000 for part in g)


def test_17_workdays():
    assert [d.isoformat() for d in workdays(date(2027, 1, 7))] == ["2027-01-07", "2027-01-08", "2027-01-11", "2027-01-12", "2027-01-13"]


def test_17_sources_and_suggestions():
    r = go("17")
    assert [p["source"] for p in r.result["plan"]][:2] == ["Handbook, page 1", "Suggestion"] and len(r.result["rules"]) == 1 and r.result["dates"][0] == "2027-01-11"


def test_17_questions():
    r = go("17", mode="question", question="How do I report sickness?")
    assert r.result["found"] and r.result["sources"][0]["page"] == 1
    r = go("17", mode="question", question="Can I bring my parrot?")
    assert not r.result["found"] and "Please ask Rui" in r.report_markdown and r.usage.ai_calls == 0
    r = go("17", mode="question", question="How do I report sickness?", answer=dict(found=True, answer="Send a pigeon", quotes=["Send a pigeon to the office"]))
    assert not r.result["found"] and "pigeon" not in r.report_markdown
    assert go("17", mode="question", question="").error.code == "INVALID_INPUT"


H = "date,employee,category,vendor,amount,receipt,currency\n"


def flags(rows, **kw):
    r = go("18", expenses=f("e.csv", H + rows), **kw)
    assert r.error is None, r.error
    return r, [x["flags"] for x in r.result["rows"]]


def test_18_exact_money():
    r, _ = flags("\n".join("2026-12-01,A%d,Meals,Cafe %d,0.10,yes," % (i, i) for i in range(30)))
    assert r.result["total"] == "3.00"


def test_18_flags():
    r, fl = flags("2026-12-01,Ana,Meals,Cafe,40.00,yes,\n2026-12-02,Ana,Meals,Cafe,40.01,yes,\n2026-12-03,Ana,Hotel,Inn,100,no,\n2027-01-01,Ana,Meals,Bar,5,yes,\n2026-12-04,Ana,Meals,Bar,1.250,yes,\n2026-12-05,Ana,Meals,Bar,abc,yes,\n2026-12-06,Ana,Meals,Bar,10,yes,USD\n2026-12-07,Ana,Meals,Bar,-5,yes,")
    want = [None, "0.01 over the Meals limit", "No receipt", "in the future", "read in two ways", "missing or not readable", "Currency is USD", "Negative amount"]
    for got, w in zip(fl, want):
        assert (not got) if w is None else any(w in x for x in got), (got, w)
    assert r.result["rows_outside_total"] == ["CSV 6", "CSV 7", "CSV 8"]


def test_18_duplicates_by_two_people():
    _, fl = flags("2026-12-01,Ana,Meals,Cafe,10,yes,\n2026-12-01,Rui,Meals,CAFE,10.00,yes,")
    assert fl[1] == ["Possible duplicate of CSV 2, by another person"]


def test_18_categories():
    r = go("18")
    src = {x["vendor"]: (x["category"], x["category_source"]) for x in r.result["rows"]}
    assert src["Bistro Um"] == ("Meals", "rule") and src["Zyx Lda"] == ("Office", "AI")
    r = go("18", answer=[dict(choices=[dict(row="CSV 6", category="Invented")])])
    assert any("No category" in x["flags"] for x in r.result["rows"])


def test_18_clean_file_costs_nothing():
    r, fl = flags("2026-12-01,Ana,Meals,Cafe,10,yes,")
    assert fl == [[]] and r.usage.ai_calls == 0 and "Nothing needs a check" in r.report_markdown


def test_18_photo():
    png = b"\x89PNG\r\n\x1a\n" + b"0" * 50
    r = go("18", expenses=None, receipts=[f("r.png", png)])
    assert r.result["total"] == "12.40" and "Amounts read from photos must be compared with the receipt" in r.human_review.reasons
    assert r._llm.calls[0]["user"][1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert go("18", receipts=[f("r.png", b"not a photo")]).error.code == "INVALID_FILE" and go("18", receipts=[f("r.exe", png)]).error.code == "INVALID_FILE"


def test_19_found_and_not_found():
    r = go("19")
    assert r.result["final_status"] == "FOUND" and r.result["sources"][0]["document"] == "Manual"
    r = go("19", question="Do you sell bicycles?")
    assert r.result["final_status"] == "NOT_FOUND" and "help@example.com" in r.result["final_answer"] and r.usage.ai_calls == 0


def test_19_answer_without_proof_is_not_used():
    r = go("19", answer=dict(status="FOUND", answer="Yes, it is waterproof.", missing="", quotes=["The blender is fully waterproof"]))
    assert r.result["final_status"] == "NOT_FOUND" and "waterproof" not in r.report_markdown and warn(r, "without real proof")


def test_19_conflict_and_sensitive():
    docs = [dict(title="A", text="The guarantee of the jug is two years."), dict(title="B", text="The guarantee of the jug is one year.")]
    r = go("19", documents=docs, question="How long is the jug guarantee?", answer=dict(status="CONFLICT", answer="Two years", missing="", quotes=["The guarantee of the jug is two years", "The guarantee of the jug is one year"]))
    assert r.result["final_status"] == "CONFLICT" and "Two years" not in r.result["final_answer"] and r.status == "needs_review"
    assert go("19", question="Is the jug safe for a baby?").status == "needs_review"


@pytest.mark.parametrize("ch,want", [
    ({}, "ELIGIBLE"),
    (dict(request_date="2027-01-09"), "ELIGIBLE"), (dict(request_date="2027-01-10"), "NOT_ELIGIBLE"),
    (dict(return_window_days=7), "NEEDS_REVIEW"), (dict(return_window_days=7, distance_sale_to_eu_consumer=False), "NOT_ELIGIBLE"),
    (dict(return_window_days=7, request_date="2026-12-24"), "NEEDS_REVIEW"), (dict(return_window_days=7, request_date="2026-12-25"), "NOT_ELIGIBLE"),
    (dict(final_sale=True), "NEEDS_REVIEW"), (dict(withdrawal_exception="custom_made"), "NOT_ELIGIBLE"),
    (dict(reason="faulty", request_date="2028-01-01"), "NEEDS_REVIEW"), (dict(customer_message="It arrived broken."), "NEEDS_REVIEW"), (dict(customer_message="chegou partido"), "NEEDS_REVIEW"),
    (dict(customer_message="It gave me a shock"), "NEEDS_REVIEW"), (dict(customer_message="My lawyer will call"), "NEEDS_REVIEW"),
    (dict(request_date="2026-12-01"), "NEEDS_REVIEW"), (dict(item_condition="unknown"), "NEEDS_REVIEW"), (dict(previous_requests=["a1|jacket"]), "NEEDS_REVIEW"),
    (dict(customer_message="I ordered the wrong size, sorry"), "ELIGIBLE")])
def test_20_rules(ch, want):
    r = go("20", **ch)
    assert r.result["decision"] == want, r.result["reasons"]
    assert r.result["refund_authorised"] is False and (r.result["return_shipment"] is not None) == (want == "ELIGIBLE")


def test_20_reply_cannot_promise_money():
    r = go("20", answer=sample("20", reply="We will refund you €50 tomorrow."))
    assert warn(r, "Nobody authorised") and r.status == "needs_review"


def test_20_bad_dates():
    assert go("20", delivery_date="2026-02-30").status == "rejected_input" and go("20", return_window_days=-1).status == "rejected_input"
