"""Real calls. They cost money and run only on purpose:

    MICROAGENTS_MODE=real OPENAI_API_KEY=... TAVILY_API_KEY=... python -m pytest -m real_api tests/test_real_api.py
"""
import os

import pytest

from microagents.core.config import Settings
from microagents.registry import AGENTS

ON = os.environ.get("MICROAGENTS_MODE") == "real"
AI, WEB = ON and os.environ.get("OPENAI_API_KEY"), ON and os.environ.get("TAVILY_API_KEY")


@pytest.mark.real_api
@pytest.mark.skipif(not AI, reason="needs MICROAGENTS_MODE=real and OPENAI_API_KEY")
@pytest.mark.parametrize("i", sorted(AGENTS))
def test_real_ai(i):
    if "search" in AGENTS[i].needs and not WEB:
        pytest.skip("needs TAVILY_API_KEY")
    data = AGENTS[i].example()
    if i == "05":
        data.update(company_name="Philips", location="Netherlands")
    r = AGENTS[i]().run(data, settings=Settings.from_env())
    print(i, r.status, r.usage.model_dump(), r.warnings)
    assert r.error is None, r.error
    assert r.mode == "real" and "Simulated" not in r.report_markdown
