"""Send the tasks of agent 15 to Trello or Notion.

Nothing is sent without approved=True. Without it, the functions return what would be sent.
Tested with a simulated server only. See docs/TEST_REPORT.md.
"""
import os

import httpx

from ..core.errors import AgentError

TBC = "To be confirmed"


def _call(client, url, **kw):
    try:
        r = client.post(url, **kw)
    except httpx.HTTPError:
        raise AgentError("NETWORK", "The service could not be reached.", True) from None
    if r.status_code in (401, 403):
        raise AgentError("AUTH", "The service rejected the credentials.")
    if r.status_code >= 400:
        raise AgentError("UPSTREAM", f"The service refused the task (HTTP {r.status_code}).", r.status_code >= 500)
    return r.json()


def _send(items, payloads, approved, one):
    if not approved:
        return {"sent": False, "would_send": payloads}
    done = []
    for item, p in zip(items, payloads):
        try:
            done.append({"task": item["task"], "ok": True, "url": one(p).get("url", "")})
        except AgentError as e:
            done.append({"task": item["task"], "ok": False, "error": e.message})
            if e.code == "AUTH":
                break
    return {"sent": True, "results": done}


def to_trello(action_items: list[dict], list_id: str, *, approved=False, client=None, env=None) -> dict:
    e = os.environ if env is None else env
    payloads = [{"idList": list_id, "name": t["task"], "desc": f"Owner: {t['owner']}\nDeadline: {t['deadline']}\nFrom the meeting: \"{t['quote']}\"", **({"due": t["deadline"]} if t["deadline"] != TBC else {})} for t in action_items]
    if approved and not (e.get("TRELLO_KEY") and e.get("TRELLO_TOKEN")):
        raise AgentError("MISSING_CREDENTIAL", "TRELLO_KEY and TRELLO_TOKEN are not configured.")
    head = {"Authorization": f'OAuth oauth_consumer_key="{e.get("TRELLO_KEY", "")}", oauth_token="{e.get("TRELLO_TOKEN", "")}"'}
    c = client or httpx.Client(timeout=30)
    return _send(action_items, payloads, approved, lambda p: _call(c, "https://api.trello.com/1/cards", json=p, headers=head))


def to_notion(action_items: list[dict], database_id: str, *, approved=False, client=None, env=None, title="Name", due="Due", owner="Owner") -> dict:
    e = os.environ if env is None else env
    text = lambda s: [{"text": {"content": s[:1900]}}]
    payloads = [{"parent": {"database_id": database_id}, "properties": {title: {"title": text(t["task"])}, owner: {"rich_text": text(t["owner"])}, **({due: {"date": {"start": t["deadline"]}}} if t["deadline"] != TBC else {})}} for t in action_items]
    if approved and not e.get("NOTION_TOKEN"):
        raise AgentError("MISSING_CREDENTIAL", "NOTION_TOKEN is not configured.")
    head = {"Authorization": f"Bearer {e.get('NOTION_TOKEN', '')}", "Notion-Version": "2022-06-28"}
    c = client or httpx.Client(timeout=30)
    return _send(action_items, payloads, approved, lambda p: _call(c, "https://api.notion.com/v1/pages", json=p, headers=head))
