import asyncio

import pytest

from app.core.config import settings
from app.query import llm, qwen


@pytest.fixture
def gemini(monkeypatch):
    calls = []

    def fake(stage, model, prompt, config):
        calls.append(stage)
        return "gemini reply"

    monkeypatch.setattr(llm._client, "generate", fake)
    return calls


@pytest.fixture
def local(monkeypatch):
    monkeypatch.setattr(settings, "QWEN_BASE_URL", "http://server:8080")
    monkeypatch.setattr(settings, "QWEN_STAGES", "query_expansion")
    calls = []

    async def fake(stage, local_input):
        calls.append(local_input)
        reply = local_reply.get("value")
        if isinstance(reply, Exception):
            raise reply
        return reply

    local_reply = {"value": '["a", "b"]'}
    monkeypatch.setattr(qwen, "generate", fake)
    return calls, local_reply


def test_tagged_input_matches_the_training_format():
    text = qwen.tagged("query_web_rewrite", question="Q?", excerpts="[doc] text", missing="")
    assert text == "<task>web_rewrite</task>\n<question>Q?</question>\n<excerpts>[doc] text</excerpts>"


def test_listed_stage_uses_the_local_model(gemini, local):
    calls, _ = local
    out = asyncio.run(llm.generate("query_expansion", "long prompt", 100, local_input="<task>expansion</task>"))
    assert out == '["a", "b"]'
    assert calls == ["<task>expansion</task>"] and gemini == []


def test_unlisted_stage_stays_on_gemini(gemini, local):
    calls, _ = local
    out = asyncio.run(llm.generate("query_history", "long prompt", 100, local_input="<task>history</task>"))
    assert out == "gemini reply" and calls == []


def test_local_failure_falls_back_to_gemini(gemini, local):
    _, reply = local
    reply["value"] = ConnectionError("server stopped")
    out = asyncio.run(llm.generate("query_expansion", "long prompt", 100, local_input="<task>expansion</task>"))
    assert out == "gemini reply" and gemini == ["query_expansion"]


def test_no_server_url_keeps_gemini(gemini, local, monkeypatch):
    monkeypatch.setattr(settings, "QWEN_BASE_URL", "")
    out = asyncio.run(llm.generate("query_expansion", "long prompt", 100, local_input="<task>expansion</task>"))
    assert out == "gemini reply"
