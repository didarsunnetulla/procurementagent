import json
import sys
from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from app.agent import agent as agent_mod
from app.agent import tools as tools_mod
from app.models import ChatRequest, Tender


def test_tool_specs_declare_required_identifiers_and_filter_types():
    specs = {spec["name"]: spec["input_schema"] for spec in tools_mod.TOOL_SPECS}

    assert specs["get_contract"]["required"] == ["contract_id"]
    assert specs["get_contract"]["properties"]["contract_id"]["type"] == "integer"
    assert specs["compare_contracts"]["required"] == ["contract_ids"]
    assert specs["compare_contracts"]["properties"]["contract_ids"] == {
        "type": "array", "items": {"type": "integer"},
    }
    assert specs["search_tenders"]["properties"]["category"]["enum"] == [
        "Товары", "Работы", "Услуги",
    ]
    assert specs["search_tenders"]["properties"]["limit"]["type"] == "integer"


def test_search_tool_validates_known_arguments_and_ignores_unknown_fields(monkeypatch):
    captured = {}

    def search_tenders(filters):
        captured["filters"] = filters
        return [Tender(id=1, number="T-1", title="Road repair")]

    monkeypatch.setattr(tools_mod, "get_source", lambda: SimpleNamespace(search_tenders=search_tenders))

    rows = tools_mod.run_tool("search_tenders", {
        "region": "Almaty", "min_amount": "1250", "limit": "2", "unused": "ignored",
    })

    assert captured["filters"].region == "Almaty"
    assert captured["filters"].min_amount == 1250
    assert captured["filters"].limit == 2
    assert "unused" not in captured["filters"].model_dump()
    assert rows[0]["number"] == "T-1"

    with pytest.raises(ValidationError):
        tools_mod.run_tool("search_tenders", {"min_amount": "not-a-number"})


def test_tool_returns_errors_for_missing_contract_and_unknown_tool(monkeypatch):
    source = SimpleNamespace(get_contract=lambda contract_id: None)
    monkeypatch.setattr(tools_mod, "get_source", lambda: source)

    assert tools_mod.run_tool("get_contract", {"contract_id": 404}) == {"error": "not found"}
    assert tools_mod.run_tool("not_a_tool", {}) == {"error": "unknown tool not_a_tool"}


def test_chat_executes_llm_selected_tool_and_returns_final_answer(monkeypatch):
    tool_call = SimpleNamespace(
        type="tool_use", name="search_contracts", input={"supplier_bin": "DEMO-BIN"}, id="tool-1",
    )
    tool_response = SimpleNamespace(stop_reason="tool_use", content=[tool_call])
    text_response = SimpleNamespace(
        stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Found one contract.")],
    )

    class FakeMessages:
        def __init__(self):
            self.responses = iter([tool_response, text_response])
            self.calls = []

        def create(self, **kwargs):
            self.calls.append({**kwargs, "messages": list(kwargs["messages"])})
            return next(self.responses)

    fake_messages = FakeMessages()
    fake_client = SimpleNamespace(messages=fake_messages)

    def fake_anthropic(api_key):
        assert api_key == "test-key"
        return fake_client

    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(Anthropic=fake_anthropic))
    monkeypatch.setattr(agent_mod, "get_settings", lambda: SimpleNamespace(
        llm_provider="anthropic", anthropic_api_key="test-key", llm_model="test-model", agent_max_steps=2,
    ))
    tool_calls = []

    def fake_run_tool(name, arguments):
        tool_calls.append((name, arguments))
        return [{"number": "DEMO-C-00001"}]

    monkeypatch.setattr(agent_mod, "run_tool", fake_run_tool)

    result = agent_mod.chat(ChatRequest(message="Find contracts for this supplier"))

    assert result == {
        "answer": "Found one contract.",
        "trace": [{"tool": "search_contracts", "input": {"supplier_bin": "DEMO-BIN"}}],
        "mode": "llm",
        "provider": "anthropic",
    }
    assert tool_calls == [("search_contracts", {"supplier_bin": "DEMO-BIN"})]
    assert fake_messages.calls[0]["tools"] == tools_mod.TOOL_SPECS
    assert fake_messages.calls[1]["messages"][-1]["content"] == [{
        "type": "tool_result",
        "tool_use_id": "tool-1",
        "content": json.dumps([{"number": "DEMO-C-00001"}], ensure_ascii=False),
    }]


def test_chat_stops_after_configured_tool_steps(monkeypatch):
    tool_call = SimpleNamespace(type="tool_use", name="analytics_summary", input={}, id="tool-1")
    response = SimpleNamespace(stop_reason="tool_use", content=[tool_call])

    class FakeMessages:
        def create(self, **kwargs):
            return response

    monkeypatch.setitem(sys.modules, "anthropic", SimpleNamespace(
        Anthropic=lambda api_key: SimpleNamespace(messages=FakeMessages()),
    ))
    monkeypatch.setattr(agent_mod, "get_settings", lambda: SimpleNamespace(
        llm_provider="anthropic", anthropic_api_key="test-key", llm_model="test-model", agent_max_steps=1,
    ))
    monkeypatch.setattr(agent_mod, "run_tool", lambda name, arguments: {"ok": True})

    result = agent_mod.chat(ChatRequest(message="Summarize procurement"))

    assert result["mode"] == "llm"
    assert result["trace"] == [{"tool": "analytics_summary", "input": {}}]
    assert "число шагов" in result["answer"]


def test_fallback_extracts_filters_and_retries_without_unmatched_query(monkeypatch):
    calls = []
    row = {
        "number": "DEMO-2026-00001-1", "title": "Road repair",
        "customer_name": "Buyer", "amount": 2_500_000,
    }

    def fake_run_tool(name, arguments):
        calls.append((name, arguments.copy()))
        return [] if len(calls) == 1 else [row]

    monkeypatch.setattr(agent_mod, "run_tool", fake_run_tool)

    result = agent_mod._fallback("Найди тендеры на ремонт в Алматы больше 2 млн")

    assert calls == [
        ("search_tenders", {
            "limit": 10, "region": "Алматы", "min_amount": 2_000_000, "query": "ремонт",
        }),
        ("search_tenders", {"limit": 10, "region": "Алматы", "min_amount": 2_000_000}),
    ]
    assert result["mode"] == "fallback"
    assert "DEMO-2026-00001-1" in result["answer"]
    assert "2 500 000 ₸" in result["answer"]


def test_fallback_selects_analytics_and_reports_no_results(monkeypatch):
    calls = []
    analytics = {
        "contracts": {"count": 1, "total_amount": 2_000, "savings_pct": 5,
                      "top_suppliers": [{"name": "Supplier", "amount": 2_000, "count": 1}]},
        "tenders": {"count": 2, "total_amount": 3_000},
    }

    def fake_run_tool(name, arguments):
        calls.append((name, arguments.copy()))
        if name == "analytics_summary":
            return analytics
        return []

    monkeypatch.setattr(agent_mod, "run_tool", fake_run_tool)
    summary = agent_mod._fallback("Сводка закупок в Алматы")
    no_results = agent_mod._fallback("Найди тендеры для несуществующего объекта")

    assert calls[0] == ("analytics_summary", {"limit": 10, "region": "Алматы"})
    assert summary["trace"][0]["tool"] == "analytics_summary"
    assert "Тендеров: 2" in summary["answer"]
    assert no_results["answer"] == "Ничего не найдено. Попробуйте изменить запрос."
    assert no_results["trace"] == []

def test_bad_tool_arguments_go_back_to_the_model():
    # The model sometimes passes a contract number where an id is expected.
    out = agent_mod._call_tool("get_contract", {"contract_id": "DEMO-C-00041"})
    assert "error" in out and "get_contract" in out["error"]
    out = agent_mod._call_tool("search_tenders", {"limit": "ten"})
    assert "error" in out
