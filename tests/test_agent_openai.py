"""The OpenAI-compatible tool-use loop (Groq by default), tested with a fake
client that returns real openai SDK objects (no network, no key needed)."""
import json
import os

os.environ["DATA_SOURCE"] = "mock"

from openai.types.chat import ChatCompletion  # noqa: E402

from app.agent import agent  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.models import ChatRequest  # noqa: E402


def _completion(message: dict) -> ChatCompletion:
    return ChatCompletion.model_validate({
        "id": "x", "object": "chat.completion", "created": 0, "model": "m",
        "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", **message}}],
    })


class FakeCompletions:
    def __init__(self, script):
        self.script, self.calls = list(script), []

    def create(self, **kw):
        self.calls.append(json.loads(json.dumps(kw, default=str)))
        return self.script.pop(0)


class FakeClient:
    def __init__(self, script):
        self.chat = type("Chat", (), {"completions": FakeCompletions(script)})()


def test_openai_loop_calls_tool_then_answers():
    get_settings.cache_clear()
    client = FakeClient([
        _completion({"content": None, "reasoning": "thinking...", "tool_calls": [{
            "id": "t1", "type": "function",
            "function": {"name": "search_contracts", "arguments": json.dumps({"min_amount": 300000000})}}]}),
        _completion({"content": "Найдено несколько крупных договоров."}),
    ])
    out = agent._chat_openai(ChatRequest(message="Договоры больше 300 млн"), client=client)

    assert out["answer"] == "Найдено несколько крупных договоров."
    assert out["trace"] == [{"tool": "search_contracts", "input": {"min_amount": 300000000}}]
    second = client.chat.completions.calls[1]["messages"]
    assistant, tool = second[-2], second[-1]
    assert assistant["role"] == "assistant" and "reasoning" not in assistant
    assert assistant["tool_calls"][0]["id"] == "t1"
    assert tool["role"] == "tool" and tool["tool_call_id"] == "t1"
    assert all(c["amount"] >= 300_000_000 for c in json.loads(tool["content"]))
    first = client.chat.completions.calls[0]
    assert first["messages"][0]["role"] == "system"
    assert {t["function"]["name"] for t in first["tools"]} >= {"search_tenders", "compare_contracts"}


def test_bad_json_arguments_do_not_crash():
    get_settings.cache_clear()
    client = FakeClient([
        _completion({"content": None, "tool_calls": [{
            "id": "t1", "type": "function", "function": {"name": "search_tenders", "arguments": "{not json"}}]}),
        _completion({"content": "ok"}),
    ])
    out = agent._chat_openai(ChatRequest(message="x"), client=client)
    assert out["answer"] == "ok" and out["trace"][0]["input"] == {}
