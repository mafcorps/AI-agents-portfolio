"""HTTP API. One address per agent, one shape for every answer."""
import hashlib
import hmac
import json
import threading
import time
from collections import OrderedDict, defaultdict, deque

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse

from . import __version__
from .core.config import Settings
from .core.contract import RunResult
from .core.errors import AgentError
from .core.runlog import RunLog
from .registry import AGENTS, describe, get_agent

MAX_BODY = 80 * 1024 * 1024
HTTP_STATUS = {"rejected_input": 422}
UPSTREAM = {"TIMEOUT": 504, "NETWORK": 502, "UPSTREAM": 502, "RATE_LIMIT": 503, "MISSING_CREDENTIAL": 503, "AUTH": 503, "QUOTA": 503}


class Recent:
    """Remembers answers for ten minutes, in memory only, so that a repeated request is not paid twice."""

    def __init__(self, ttl=600, size=200):
        self.ttl, self.size, self.items, self.lock = ttl, size, OrderedDict(), threading.Lock()
        self.busy: dict = {}

    def claim(self, key, digest):
        with self.lock:
            now = time.monotonic()
            while self.items and next(iter(self.items.values()))[0] < now - self.ttl:
                self.items.popitem(last=False)
            if key in self.items:
                _, d, res = self.items[key]
                if d != digest:
                    raise HTTPException(409, "This Idempotency-Key was used with another input.")
                return res
            if key in self.busy:
                raise HTTPException(409, "The same request is still running.")
            self.busy[key] = digest
            return None

    def finish(self, key, res):
        with self.lock:
            digest = self.busy.pop(key, None)
            if res is not None and res[1] < 500:
                self.items[key] = (time.monotonic(), digest, res)
                while len(self.items) > self.size:
                    self.items.popitem(last=False)


def create_app(settings: Settings | None = None, per_minute: int = 60, run_options: dict | None = None) -> FastAPI:
    s = settings or Settings.from_env()
    app = FastAPI(title="Micro Agents", version=__version__, docs_url=None if s.mode == "production" else "/docs", redoc_url=None, openapi_url=None if s.mode == "production" else "/openapi.json")
    log, recent, hits, lock = RunLog(s.log_path), Recent(), defaultdict(deque), threading.Lock()

    def auth(request: Request, x_api_key: str = Header("")):
        if s.service_api_key:
            if not hmac.compare_digest(x_api_key.encode(), s.service_api_key.encode()):
                raise HTTPException(401, "Wrong or missing X-API-Key.")
        elif request.client and request.client.host not in ("127.0.0.1", "::1", "testclient"):
            raise HTTPException(403, "Set SERVICE_API_KEY to use this service from another computer.")
        who, now = request.client.host if request.client else "-", time.monotonic()
        with lock:
            q = hits[who]
            while q and q[0] < now - 60:
                q.popleft()
            if len(q) >= per_minute:
                raise HTTPException(429, "Too many requests. Wait a minute.", {"Retry-After": "60"})
            q.append(now)

    @app.get("/health")
    def health():
        return {"status": "ok", "version": __version__, "mode": s.mode}

    @app.get("/v1/agents", dependencies=[Depends(auth)])
    def agents():
        return [describe(a) for a in AGENTS.values()]

    @app.get("/v1/status", dependencies=[Depends(auth)])
    def status():
        """Tells which services are configured, never their keys."""
        return {"mode": s.mode, "model": "mock" if s.mode == "mock" else s.model, "openai_configured": bool(s.openai_api_key), "tavily_configured": bool(s.tavily_api_key), "agents": len(AGENTS)}

    @app.get("/v1/agents/{agent_id}/schema", dependencies=[Depends(auth)])
    def schema(agent_id: str):
        try:
            a = get_agent(agent_id)
        except AgentError as e:
            raise HTTPException(404, e.message) from None
        return {**describe(type(a)), "input": a.Input.model_json_schema(), "output": RunResult.model_json_schema(), "example": a.example()}

    @app.post("/v1/agents/{agent_id}/run", dependencies=[Depends(auth)])
    async def run(agent_id: str, request: Request, idempotency_key: str = Header("", max_length=200)):
        try:
            a = get_agent(agent_id)
        except AgentError as e:
            raise HTTPException(404, e.message) from None
        body, size = [], 0
        async for part in request.stream():
            size += len(part)
            if size > MAX_BODY:
                raise HTTPException(413, "The request is larger than 80 MB.")
            body.append(part)
        raw = b"".join(body)
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError
        except (ValueError, RecursionError):
            raise HTTPException(400, "Send a JSON object.") from None
        from starlette.concurrency import run_in_threadpool

        key = (a.id, idempotency_key) if idempotency_key else None
        if key and (old := recent.claim(key, hashlib.sha256(raw).hexdigest())):
            return JSONResponse(old[0], old[1], {"Idempotent-Replay": "true"})
        res = None
        try:
            r = await run_in_threadpool(lambda: a.run(data, settings=s, log=log, **(run_options or {})))
            code = HTTP_STATUS.get(r.status) or (UPSTREAM.get(r.error.code, 500) if r.error else 200)
            res = (r.model_dump(mode="json"), code)
            return JSONResponse(*res)
        finally:
            if key:
                recent.finish(key, res)

    return app
