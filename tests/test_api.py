import threading

import httpx
import pytest
from fastapi.testclient import TestClient

from microagents.api import create_app
from microagents.core.config import Settings
from microagents.core.errors import AgentError
from microagents.core.llm import MockProvider
from microagents.integrations.tasks import to_notion, to_trello
from microagents.registry import AGENTS

KEY = "k" * 32


def client(per_minute=1000, run_options=None, **kw):
    return TestClient(create_app(Settings(log_path="", **kw), per_minute, run_options), raise_server_exceptions=False)


@pytest.mark.parametrize("i", sorted(AGENTS))
def test_every_agent_over_http(i):
    c = client()
    s = c.get(f"/v1/agents/{i}/schema").json()
    r = c.post(f"/v1/agents/{i}/run", json=s["example"])
    assert r.status_code == 200 and r.json()["agent_id"] == i and set(r.json()) == set(s["output"]["properties"])
    assert c.post(f"/v1/agents/{i}/run", json={}).status_code == 422


def test_key_is_needed():
    c = client(service_api_key=KEY, mode="production")
    assert c.get("/health").status_code == 200
    for h in ({}, {"X-API-Key": "wrong"}, {"X-API-Key": "é".encode()}):
        assert c.get("/v1/agents", headers=h).status_code == 401 and c.post("/v1/agents/20/run", json={}, headers=h).status_code == 401
    assert len(c.get("/v1/agents", headers={"X-API-Key": KEY}).json()) == 20 and c.get("/docs").status_code == 404


def test_other_computers_are_refused_without_a_key():
    app = create_app(Settings(log_path=""))
    assert TestClient(app, client=("192.168.1.5", 1)).get("/v1/agents").status_code == 403


def test_bad_requests():
    c = client()
    assert c.post("/v1/agents/99/run", json={}).status_code == 404 and c.post("/v1/agents/20/run", content="{").status_code == 400 and c.post("/v1/agents/20/run", json=[1]).status_code == 400


def test_rate_limit():
    c = client(per_minute=2)
    assert [c.get("/v1/agents").status_code for _ in range(3)] == [200, 200, 429]


def test_same_request_is_not_paid_twice():
    m = MockProvider()
    m.sample = AGENTS["20"].sample_output
    c = client(run_options={"llm": m})
    ex, h = AGENTS["20"].example(), {"Idempotency-Key": "abc"}
    a, b = c.post("/v1/agents/20/run", json=ex, headers=h), c.post("/v1/agents/20/run", json=ex, headers=h)
    assert a.json() == b.json() and b.headers["idempotent-replay"] == "true" and len(m.calls) == 1
    assert c.post("/v1/agents/20/run", json={**ex, "item": "Hat"}, headers=h).status_code == 409


def test_same_request_at_the_same_time_and_retry_after_failure():
    gate, inside = threading.Event(), threading.Event()
    n = []

    def slow(system, user, schema):
        n.append(1)
        if len(n) == 1:
            inside.set()
            gate.wait(5)
            raise AgentError("TIMEOUT", "Slow", True)
        return AGENTS["20"].sample_output(system, user, schema)

    m = MockProvider()
    m.sample = slow
    c = client(run_options={"llm": m})
    ex, h, out = AGENTS["20"].example(), {"Idempotency-Key": "z"}, []
    t = threading.Thread(target=lambda: out.append(c.post("/v1/agents/20/run", json=ex, headers=h).status_code))
    t.start()
    inside.wait(5)
    assert c.post("/v1/agents/20/run", json=ex, headers=h).status_code == 409
    gate.set()
    t.join()
    assert out == [504] and c.post("/v1/agents/20/run", json=ex, headers=h).status_code == 200


def test_status_never_shows_keys():
    t = client(mode="real", openai_api_key="sk-secret", tavily_api_key="tvly-secret").get("/v1/status").text
    assert "secret" not in t and '"openai_configured":true' in t


ITEMS = [dict(task="Print", owner="Rui", deadline="2026-12-25", quote="q"), dict(task="Call", owner="To be confirmed", deadline="To be confirmed", quote="q")]


def test_tasks_are_never_sent_without_approval():
    def no(req):
        raise AssertionError("sent")

    c = httpx.Client(transport=httpx.MockTransport(no))
    a, b = to_trello(ITEMS, "L", client=c), to_notion(ITEMS, "D", client=c)
    assert not a["sent"] and a["would_send"][0]["due"] == "2026-12-25" and "due" not in a["would_send"][1] and not b["sent"]


def test_tasks_with_approval_on_a_simulated_server():
    seen = []

    def h(req):
        seen.append(req)
        return httpx.Response(200 if len(seen) == 1 else 500, json={"url": "https://x"})

    c = httpx.Client(transport=httpx.MockTransport(h))
    r = to_trello(ITEMS, "L", approved=True, client=c, env={"TRELLO_KEY": "a", "TRELLO_TOKEN": "tok"})
    assert [x["ok"] for x in r["results"]] == [True, False] and "tok" not in str(seen[0].url)
    for fn in (to_trello, to_notion):
        with pytest.raises(AgentError):
            fn(ITEMS, "L", approved=True, env={})
