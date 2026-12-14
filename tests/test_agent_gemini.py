"""The Gemini tool-use loop, tested with a fake client that returns real
google-genai response objects (no network, no key needed)."""
import os

os.environ["DATA_SOURCE"] = "mock"

from google.genai import types  # noqa: E402

from app.agent import agent  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.models import ChatRequest  # noqa: E402


def _resp(*parts: types.Part) -> types.GenerateContentResponse:
    return types.GenerateContentResponse(
        candidates=[types.Candidate(content=types.Content(role="model", parts=list(parts)))])


class FakeModels:
    def __init__(self, script):
        self.script = list(script)
        self.calls = []

    def generate_content(self, **kw):
        self.calls.append(kw)
        return self.script.pop(0)


class FakeClient:
    def __init__(self, script):
        self.models = FakeModels(script)


def test_gemini_loop_calls_tool_then_answers():
    get_settings.cache_clear()
    client = FakeClient([
        _resp(types.Part(function_call=types.FunctionCall(
            id="c1", name="search_tenders", args={"region": "Алматы", "query": "ремонт"}))),
        _resp(types.Part(text="Нашёл тендеры на ремонт в Алматы.")),
    ])
    out = agent._chat_gemini(ChatRequest(message="ремонт в Алматы"), client=client)

    assert out["answer"] == "Нашёл тендеры на ремонт в Алматы."
    assert out["trace"] == [{"tool": "search_tenders", "input": {"region": "Алматы", "query": "ремонт"}}]
    # second request must carry the model turn and the tool result back to the model
    second = client.models.calls[1]["contents"]
    assert second[-2].role == "model"
    fr = second[-1].parts[0].function_response
    assert fr.name == "search_tenders" and fr.id == "c1"
    assert all(t["region"] == "Алматы" for t in fr.response["result"])
    # tools were declared and automatic function calling is off
    cfg = client.models.calls[0]["config"]
    names = {f.name for f in cfg.tools[0].function_declarations}
    assert {"search_tenders", "compare_contracts", "analytics_summary"} <= names
    assert cfg.automatic_function_calling.disable is True


def test_provider_selection(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    get_settings.cache_clear()
    assert agent.chat(ChatRequest(message="тендеры в Астане"))["mode"] == "fallback"

    monkeypatch.setenv("GEMINI_API_KEY", "AQ.test")
    get_settings.cache_clear()
    called = {}
    monkeypatch.setattr(agent, "_chat_gemini", lambda req: called.setdefault("g", True) and {"mode": "llm"})
    agent.chat(ChatRequest(message="x"))
    assert called.get("g")
    get_settings.cache_clear()
