"""Web search (Tavily) and article reader. Results are untrusted content."""
import ipaddress
import time
from urllib.parse import urlsplit

import httpx

from .errors import AgentError
from .llm import post


def safe_url(url: str) -> str:
    """Accept only public http(s) addresses."""
    try:
        p = urlsplit((url or "").strip())
        host = (p.hostname or "").lower()
        port_ok = p.port in (None, 80, 443)
    except ValueError:
        raise AgentError("INVALID_INPUT", "The web address is not valid.") from None
    bad = p.scheme not in ("http", "https") or not host or p.username or not port_ok or "." not in host or host.endswith((".local", ".internal", ".localhost"))
    try:
        ipaddress.ip_address(host)
        bad = True
    except ValueError:
        pass
    if bad:
        raise AgentError("INVALID_INPUT", "The web address must be a public http or https page.")
    return p.geturl()


class TavilySearch:
    real = True

    def __init__(self, settings, client: httpx.Client | None = None, sleep=time.sleep):
        if not settings.tavily_api_key:
            raise AgentError("MISSING_CREDENTIAL", "TAVILY_API_KEY is not configured.")
        self.s, self.sleep, self.credits = settings, sleep, 0
        self.client = client or httpx.Client(timeout=min(settings.timeout_seconds, 60))

    def search(self, query: str, *, topic="general", time_range=None, depth="advanced", max_results=8) -> list[dict]:
        body = {"query": query[:400], "topic": topic, "search_depth": depth, "max_results": max_results}
        if time_range:
            body["time_range"] = time_range
        r = post(self.client, f"{self.s.tavily_base_url}/search", self.s.max_retries, self.sleep, service="search service",
                 json=body, headers={"Authorization": f"Bearer {self.s.tavily_api_key}"})
        self.credits += 2 if depth == "advanced" else 1
        try:
            raw = r.json()["results"]
        except (ValueError, KeyError, TypeError):
            raise AgentError("UPSTREAM", "The search service sent an unreadable answer.", True) from None
        out, seen = [], set()
        for x in raw:
            url = str(x.get("url") or "")
            if not url.startswith(("http://", "https://")) or url in seen:
                continue
            seen.add(url)
            out.append({"title": str(x.get("title") or "")[:200], "url": url, "date": str(x.get("published_date") or ""), "content": str(x.get("content") or "")[:2500]})
        return out


class MockSearch:
    real = False

    def __init__(self, results=None):
        self.results, self.credits, self.queries = results or [], 0, []

    def search(self, query, **kw):
        self.queries.append((query, kw))
        if isinstance(self.results, Exception):
            raise self.results
        return [dict(r) for r in self.results]


class Reader:
    """Reads a public article through a reader service, so this server never opens the address itself."""

    def __init__(self, settings, client: httpx.Client | None = None):
        self.base = settings.reader_base_url
        self.client = client or httpx.Client(timeout=45)

    def read(self, url: str) -> str:
        url = safe_url(url)
        try:
            r = self.client.get(self.base + url)
        except httpx.HTTPError:
            raise AgentError("NETWORK", "The article could not be opened. Paste its text instead.", True) from None
        if r.status_code >= 400 or len(r.text.strip()) < 200:
            raise AgentError("ARTICLE_UNREADABLE", "The article could not be read. Paste its text instead.")
        return r.text[:60000]
