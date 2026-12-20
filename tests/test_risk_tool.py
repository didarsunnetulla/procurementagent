"""Tests for the find_risk_flags agent tool and the shared risk rules."""
import os

os.environ["DATA_SOURCE"] = "mock"

from app.agent.agent import _fallback  # noqa: E402
from app.agent.tools import TOOL_SPECS, run_tool  # noqa: E402
from app.models import Contract  # noqa: E402
from app.services.analytics import risk_flag_codes, risk_flags  # noqa: E402


def _c(**kw) -> Contract:
    return Contract(**{"id": 1, "number": "DEMO-C-1", "amount": 90.0, "planned_amount": 100.0, **kw})


def test_risk_rules():
    assert risk_flag_codes(_c()) == []
    assert risk_flag_codes(_c(method="Из одного источника")) == ["single_source"]
    assert risk_flag_codes(_c(amount=100.0)) == ["no_savings"]
    assert risk_flag_codes(_c(status="Расторгнут")) == ["terminated"]
    assert risk_flags(_c(status="Расторгнут")) == ["Договор расторгнут"]


def test_tool_is_registered():
    assert "find_risk_flags" in {t["name"] for t in TOOL_SPECS}


def test_find_risk_flags_filters_by_flag_and_category():
    out = run_tool("find_risk_flags", {"category": "Работы", "flag": "terminated"})
    assert out["contracts"] and out["flagged_count"] == len(out["contracts"])
    for r in out["contracts"]:
        assert "Договор расторгнут" in r["risk_flags"] and r["status"] == "Расторгнут"
    full = run_tool("search_contracts", {"category": "Работы", "limit": 1000})
    assert out["checked_contracts"] == len(full)


def test_find_risk_flags_limit_and_unknown_flag():
    out = run_tool("find_risk_flags", {"limit": 2, "flag": "nonsense"})  # unknown flag = any flag
    assert len(out["contracts"]) == 2 and out["flagged_count"] > 2


def test_get_contract_includes_risk_flags():
    assert "risk_flags" in run_tool("get_contract", {"contract_id": 5002})


def test_fallback_routes_risk_questions():
    res = _fallback("Покажи расторгнутые договоры")
    assert res["trace"][0]["tool"] == "find_risk_flags"
    assert res["trace"][0]["input"]["flag"] == "terminated"
    assert "DEMO-C-" in res["answer"]
