"""AI providers. Real calls use any OpenAI-compatible /chat/completions endpoint with a JSON schema."""
import json
import re
import time
from typing import Any, Protocol

import httpx
from pydantic import BaseModel, ValidationError

from .errors import AgentError

DROP = {"title", "default", "minLength", "maxLength", "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "minItems", "maxItems", "pattern", "format"}


def limits(node: dict) -> str:
    """The limits in words. Strict mode does not take all of them, so the AI must read them."""
    def span(lo, hi, unit):
        if lo is not None and lo == hi:
            return f"exactly {lo}{unit}"
        return " and ".join(x for x in (f"at least {lo}{unit}" if lo else "", f"at most {hi}{unit}" if hi is not None else "") if x)

    if node.get("type") == "array":
        return span(node.get("minItems"), node.get("maxItems"), " items")
    if node.get("type") == "string":
        return span(node.get("minLength"), node.get("maxLength"), " characters")
    if "minimum" in node and "maximum" in node:
        return f"from {node['minimum']} to {node['maximum']}"
    return ""


def strict_schema(model: type[BaseModel]) -> dict:
    """Pydantic schema in the subset strict mode takes. The dropped limits are still checked locally."""

    def walk(node: Any, in_props: bool = False) -> Any:
        if isinstance(node, list):
            return [walk(n) for n in node]
        if not isinstance(node, dict):
            return node
        out = {k: walk(v, k in ("properties", "$defs")) for k, v in node.items() if in_props or k not in DROP}
        if not in_props and (rule := limits(node)):
            out["description"] = f"{out['description']}. Give {rule}" if out.get("description") else f"Give {rule}"
        if not in_props and out.get("type") == "object":
            out["additionalProperties"] = False
            out["required"] = list(out.get("properties", {}))
        return out

    return walk(model.model_json_schema())


class Provider(Protocol):
    name: str
    model: str

    def complete(self, system: str, user: Any, schema: type[BaseModel]) -> tuple[str, int, int]: ...


def post(client: httpx.Client, url: str, retries: int, sleep=time.sleep, service: str = "AI service", **kw) -> httpx.Response:
    """POST with a timeout and retries for rate limits, server errors and network failures."""
    for attempt in range(retries + 1):
        last = attempt == retries
        try:
            r = client.post(url, **kw)
        except httpx.TimeoutException:
            if last:
                raise AgentError("TIMEOUT", f"The {service} took too long to answer.", True) from None
        except httpx.HTTPError:
            if last:
                raise AgentError("NETWORK", f"The {service} could not be reached.", True) from None
        else:
            if r.status_code < 400:
                return r
            if r.status_code in (401, 403):
                raise AgentError("AUTH", f"The {service} rejected the API key.")
            if r.status_code == 429 and "insufficient_quota" in r.text:
                raise AgentError("QUOTA", f"The {service} account has no credit left.")
            if r.status_code not in (408, 409, 429) and r.status_code < 500:
                raise AgentError("BAD_REQUEST", f"The {service} refused the request (HTTP {r.status_code}).")
            if last:
                code = "RATE_LIMIT" if r.status_code == 429 else "UPSTREAM"
                raise AgentError(code, f"The {service} is not available right now (HTTP {r.status_code}).", True)
            wait = r.headers.get("retry-after", "")
            sleep(min(float(wait) if re.fullmatch(r"\d+(\.\d+)?", wait) else 2.0 ** attempt, 20))
            continue
        sleep(2.0 ** attempt)
    raise AssertionError("unreachable")


class OpenAIProvider:
    name = "openai"

    def __init__(self, settings, client: httpx.Client | None = None, sleep=time.sleep):
        if not settings.openai_api_key:
            raise AgentError("MISSING_CREDENTIAL", "OPENAI_API_KEY is not configured.")
        self.s, self.model, self.sleep = settings, settings.model, sleep
        self.client = client or httpx.Client(timeout=settings.timeout_seconds)
        self.headers = {"Authorization": f"Bearer {settings.openai_api_key}"}

    def complete(self, system, user, schema):
        body = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_schema", "json_schema": {"name": schema.__name__, "strict": True, "schema": strict_schema(schema)}},
        }
        if self.model.startswith(("gpt-5", "gpt-6", "o")):
            body["reasoning_effort"] = self.s.reasoning_effort
        r = post(self.client, f"{self.s.openai_base_url}/chat/completions", self.s.max_retries, self.sleep, json=body, headers=self.headers)
        try:
            d = r.json()
            choice, usage = d["choices"][0], d.get("usage") or {}
            msg = choice["message"]
        except (ValueError, KeyError, IndexError, TypeError):
            raise AgentError("UPSTREAM", "The AI service sent an unreadable answer.", True) from None
        if msg.get("refusal"):
            raise AgentError("AI_REFUSED", "The AI declined this request.")
        if choice.get("finish_reason") == "length":
            raise AgentError("AI_OUTPUT_CUT", "The AI answer was too long and was cut. Try a shorter input.")
        return msg.get("content") or "", int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))

    def transcribe(self, name: str, data: bytes) -> str:
        if len(data) > 25 * 1024 * 1024:
            raise AgentError("FILE_TOO_LARGE", "Audio files can have up to 25 MB.")
        r = post(self.client, f"{self.s.openai_base_url}/audio/transcriptions", self.s.max_retries, self.sleep, service="transcription service",
                 data={"model": self.s.transcribe_model}, files={"file": (name, data)}, headers=self.headers)
        text = r.json().get("text", "")
        if not text.strip():
            raise AgentError("EMPTY_TRANSCRIPT", "No speech was found in the audio.")
        return text


class MockProvider:
    """Offline provider. Answers with the agent's own sample. It proves the wiring, never the quality."""
    name, model = "mock", "mock"

    def __init__(self, answers=None):
        self.answers, self.calls = list(answers or []), []

    def complete(self, system, user, schema):
        self.calls.append({"system": system, "user": user, "schema": schema.__name__})
        a = self.answers.pop(0) if self.answers else getattr(self, "sample", None)
        if isinstance(a, Exception):
            raise a
        if callable(a):
            a = a(system, user, schema)
        text = a if isinstance(a, str) else json.dumps(a.model_dump() if isinstance(a, BaseModel) else a, default=str)
        return text, 0, 0

    def transcribe(self, name, data):
        return "Simulated transcript. No audio was processed."


def parse(text: str, schema: type[BaseModel]) -> BaseModel:
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (text or "").strip())
    try:
        return schema.model_validate_json(t)
    except ValidationError as e:
        errors = e.errors()
        if any(x["type"] != "too_long" for x in errors):
            raise
        data = json.loads(t)  # only lists with extra items: keep the first ones
        for x in errors:
            node = data
            for k in x["loc"]:
                node = node[k]
            del node[x["ctx"]["max_length"]:]
        return schema.model_validate(data)


def short_errors(e: ValidationError) -> str:
    return "; ".join(f"{'.'.join(map(str, x['loc'])) or 'answer'}: {x['msg']}" for x in e.errors()[:8])
