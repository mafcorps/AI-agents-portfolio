"""One JSON line per run. It stores numbers and codes only: no inputs, outputs, names or keys."""
import json
import os
import threading

_lock = threading.Lock()


class RunLog:
    def __init__(self, path: str | None):
        self.path = path

    def write(self, r) -> None:
        if not self.path:
            return
        line = json.dumps({
            "at": r.started_at, "run_id": r.run_id, "agent": r.agent_id, "version": r.version, "mode": r.mode, "status": r.status,
            "duration_ms": r.duration_ms, "ai_calls": r.usage.ai_calls, "input_tokens": r.usage.input_tokens, "output_tokens": r.usage.output_tokens,
            "search_credits": r.usage.search_credits, "cost_usd": r.usage.estimated_cost_usd, "warnings": len(r.warnings),
            "human_review": r.human_review.required, "error": r.error.code if r.error else None})
        with _lock:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            with open(self.path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
