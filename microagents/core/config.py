"""All settings come from environment variables. Nothing secret lives in code."""
import os
from dataclasses import dataclass, field

MODES = ("mock", "real", "production")


@dataclass(frozen=True)
class Settings:
    mode: str = "mock"
    openai_api_key: str = field(default="", repr=False)
    openai_base_url: str = "https://api.openai.com/v1"
    model: str = "gpt-6-luna"
    reasoning_effort: str = "low"
    transcribe_model: str = "gpt-transcribe"
    tavily_api_key: str = field(default="", repr=False)
    tavily_base_url: str = "https://api.tavily.com"
    reader_base_url: str = "https://r.jina.ai/"
    service_api_key: str = field(default="", repr=False)
    timeout_seconds: float = 120.0
    max_retries: int = 2
    max_ai_calls: int = 60
    log_path: str = "runs/runs.jsonl"

    @classmethod
    def from_env(cls, env=None) -> "Settings":
        e = os.environ if env is None else env
        get = lambda k, d="": (e.get(k) or d).strip()
        mode = get("MICROAGENTS_MODE", "mock").lower()
        if mode not in MODES:
            raise ValueError(f"MICROAGENTS_MODE must be one of {', '.join(MODES)}")
        s = cls(
            mode=mode,
            openai_api_key=get("OPENAI_API_KEY"),
            openai_base_url=get("OPENAI_BASE_URL", cls.openai_base_url).rstrip("/"),
            model=get("MICROAGENTS_MODEL", cls.model),
            reasoning_effort=get("MICROAGENTS_REASONING_EFFORT", cls.reasoning_effort),
            transcribe_model=get("MICROAGENTS_TRANSCRIBE_MODEL", cls.transcribe_model),
            tavily_api_key=get("TAVILY_API_KEY"),
            tavily_base_url=get("TAVILY_BASE_URL", cls.tavily_base_url).rstrip("/"),
            reader_base_url=get("READER_BASE_URL", cls.reader_base_url),
            service_api_key=get("SERVICE_API_KEY"),
            timeout_seconds=float(get("MICROAGENTS_TIMEOUT", "120")),
            max_retries=int(get("MICROAGENTS_MAX_RETRIES", "2")),
            max_ai_calls=int(get("MICROAGENTS_MAX_AI_CALLS", "60")),
            log_path=get("MICROAGENTS_LOG", cls.log_path),
        )
        if s.mode == "production" and len(s.service_api_key) < 24:
            raise ValueError("Production mode needs SERVICE_API_KEY with at least 24 characters")
        return s
