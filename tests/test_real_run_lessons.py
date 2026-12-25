"""Mistakes seen in the first run with the real AI, on 25 December 2026."""
import copy

import pytest

from microagents.agents.a04_local_seo import Output as SeoOutput
from microagents.core.config import Settings
from microagents.core.llm import MockProvider, strict_schema
from microagents.registry import AGENTS


def go(i, change=None, **data):
    a = AGENTS[i]
    out = copy.deepcopy(a.sample_output("", "", a.Output))
    out = change(out) or out if change else out
    return a().run({**a.example(), **data}, settings=Settings(mode="mock"), llm=MockProvider([out, out]))


def test_the_ai_can_read_the_limits():
    p = strict_schema(SeoOutput)["properties"]
    assert p["keywords"]["description"] == "Give exactly 10 items" and "at least 2 items and at most 6 items" in p["first_7_days"]["description"]
    assert "minItems" not in p["keywords"]


def test_extra_items_are_cut_but_missing_items_still_fail():
    r = go("04", lambda o: o["keywords"].extend(["a", "b"]) or o["kpis"].append("x"))
    assert r.error is None and len(r.result["keywords"]) == 10 and len(r.result["kpis"]) == 5 and r.usage.ai_calls == 1
    r = go("04", lambda o: o.update(keywords=o["keywords"][:9]))
    assert r.error.code == "AI_OUTPUT_INVALID" and "keywords" in r.error.message


def test_05_leaves_out_facts_about_another_company():
    r = go("05", lambda o: o.update(same_company="no", first_message="I couldn't verify from the search results who you are."))
    assert r.result["facts"] == [] and r.result["pain_points"] == [] and r.evidence == []
    assert any("our research" in x for x in r.human_review.reasons)


@pytest.mark.parametrize("answer", [[], [dict(row="3", question="Was this paid twice?")]])
def test_18_every_flag_gets_a_question(answer):
    a = AGENTS["18"]
    llm = MockProvider([dict(choices=[]), dict(main_point="Check these.", questions=answer)])
    r = a().run(a.example(), settings=Settings(mode="mock"), llm=llm)
    q = {x["row"]: x["question"] for x in r.result["questions"]}
    assert set(q) == {"CSV 3", "CSV 4", "CSV 5", "CSV 6"}
    assert "15.00 over the Meals limit" in q["CSV 4"] and (not answer or q["CSV 3"] == "Was this paid twice?")


def test_16_does_not_call_a_topic_missing_when_it_is_there():
    silent = go("16").result["topics_not_mentioned"]
    assert "Price changes" not in silent and "Governing law" not in silent and "Confidentiality" in silent


def test_11_says_when_no_clip_is_good():
    assert "No good clip was found" in go("11", lambda o: o.update(clips=[])).report_markdown
