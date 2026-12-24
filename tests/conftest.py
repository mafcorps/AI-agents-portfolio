import base64
import sys
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from microagents.core.config import Settings  # noqa: E402
from microagents.core.llm import MockProvider  # noqa: E402
from microagents.core.search import MockSearch  # noqa: E402
from microagents.registry import AGENTS  # noqa: E402

TODAY = date(2026, 12, 24)


def f(name, content):
    raw = content if isinstance(content, bytes) else content.encode()
    return {"filename": name, "content_base64": base64.b64encode(raw).decode()}


def go(agent_id, payload=None, answer=None, results=None, run_mode="mock", llm=None, **change):
    """Run one agent with a simulated AI answer. `change` edits the built-in example."""
    a = AGENTS[agent_id]()
    data = payload if payload is not None else {**a.example(), **change}
    if llm is None:
        llm = MockProvider(answer if isinstance(answer, list) else [answer] if answer is not None else [])
        llm.sample = a.sample_output
    search = MockSearch(results if results is not None else getattr(a, "sample_results", None))
    r = a.run(data, settings=Settings(mode=run_mode), llm=llm, search=search, today=TODAY)
    r.__dict__["_llm"] = llm
    return r


def sample(agent_id, user="", schema=None, **change):
    a = AGENTS[agent_id]
    return {**a.sample_output("", user, schema or a.Output), **change}


@pytest.fixture
def today():
    return TODAY


def pdf(*pages):
    """A tiny real PDF with one text line per page, built by hand."""
    objs, kids = [], []
    n = 3
    for t in pages:
        kids.append(f"{n} 0 R")
        t = t.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        lines = [t[i:i + 90] for i in range(0, len(t), 90)] or [""]
        stream = "BT /F1 10 Tf 40 780 Td 12 TL " + " ".join(f"({x}) Tj T*" for x in lines) + " ET"
        objs.append(f"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Resources<</Font<</F1<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>>>>>/Contents {n + 1} 0 R>>")
        objs.append(f"<</Length {len(stream)}>>stream\n{stream}\nendstream")
        n += 2
    objs = ["<</Type/Catalog/Pages 2 0 R>>", f"<</Type/Pages/Kids[{' '.join(kids)}]/Count {len(pages)}>>"] + objs
    out, pos = b"%PDF-1.4\n", []
    for i, o in enumerate(objs, 1):
        pos.append(len(out))
        out += f"{i} 0 obj\n{o}\nendobj\n".encode("latin-1")
    x = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{p:010d} 00000 n \n".encode() for p in pos)
    return out + f"trailer<</Size {len(objs) + 1}/Root 1 0 R>>\nstartxref\n{x}\n%%EOF".encode()
