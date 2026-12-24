"""Command line: python -m microagents list | schema ID | example ID | run ID [input.json] | serve"""
import argparse
import json
import os
import sys

from .core.config import Settings
from .core.errors import AgentError
from .core.runlog import RunLog
from .registry import AGENTS, get_agent


def load_env(path=".env") -> None:
    """Read KEY=value lines from .env. Variables that are already set win."""
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        for line in f:
            k, sep, v = line.strip().partition("=")
            if sep and not k.startswith("#"):
                os.environ.setdefault(k.strip(), v.strip().strip("\"'"))


def main(argv=None) -> int:
    load_env()
    p = argparse.ArgumentParser(prog="microagents")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list")
    for c in ("schema", "example"):
        sub.add_parser(c).add_argument("agent")
    r = sub.add_parser("run")
    r.add_argument("agent")
    r.add_argument("input", nargs="?", help="JSON file. Without it, the built-in example is used")
    r.add_argument("--json", action="store_true", help="Print the full answer instead of the report")
    v = sub.add_parser("serve")
    v.add_argument("--host", default="127.0.0.1")
    v.add_argument("--port", type=int, default=8020)
    a = p.parse_args(argv)
    try:
        if a.cmd == "list":
            for x in AGENTS.values():
                print(f"{x.id}  {x.name:28} {x.tagline}")
        elif a.cmd == "schema":
            print(json.dumps(get_agent(a.agent).Input.model_json_schema(), indent=2))
        elif a.cmd == "example":
            print(json.dumps(get_agent(a.agent).example(), indent=2, ensure_ascii=False))
        elif a.cmd == "serve":
            import uvicorn

            from .api import create_app
            uvicorn.run(create_app(), host=a.host, port=a.port, access_log=False)
        else:
            s, agent = Settings.from_env(), get_agent(a.agent)
            if a.input:
                with open(a.input, encoding="utf-8") as f:
                    data = json.load(f)
            else:
                data = agent.example()
            res = agent.run(data, settings=s, log=RunLog(s.log_path))
            if a.json:
                print(res.model_dump_json(indent=2))
            else:
                print(res.report_markdown or f"{res.status}: {res.error.message}")
                for w in res.warnings:
                    print(f"\n! {w}", file=sys.stderr)
                print(f"\n[{res.status}, {res.mode}, {res.usage.ai_calls} AI calls, about {res.usage.estimated_cost_usd} USD]", file=sys.stderr)
            return 0 if res.error is None else 1
    except AgentError as e:
        print(e.message, file=sys.stderr)
        return 2
    except (OSError, ValueError) as e:
        print(f"Problem: {e}", file=sys.stderr)
        return 2
    return 0
