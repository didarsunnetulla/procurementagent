"""Tests for the evaluation harness itself: a correct answer must pass,
a hallucinated record number must be caught."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

import run_eval  # noqa: E402

CASES = {c["id"]: c for c in json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))}


def test_every_case_has_non_empty_ground_truth():
    for case in CASES.values():
        gt = run_eval.ground_truth(case)
        if case["type"] != "analytics":
            assert gt["ids"], f"{case['id']} has empty ground truth"


def test_perfect_search_answer_passes():
    case = CASES["s01"]
    gt = run_eval.ground_truth(case)
    answer = "Нашёл: " + ", ".join(sorted(gt["ids"]))
    ok, faithful, _ = run_eval.check_answer(case, gt, answer)
    assert ok and faithful


def test_hallucinated_id_is_caught():
    case = CASES["s01"]
    gt = run_eval.ground_truth(case)
    answer = ", ".join(sorted(gt["ids"])) + ", DEMO-2026-99999-1"
    ok, faithful, _ = run_eval.check_answer(case, gt, answer)
    assert ok and not faithful


@pytest.mark.parametrize("hyphen", ["-", "\u2010", "\u2011", "\u2012", "\u2013", "\u2014", "\u2015", "\u2212"])
def test_search_answer_accepts_ascii_and_unicode_identifier_hyphens(hyphen):
    case = CASES["s01"]
    gt = run_eval.ground_truth(case)
    answer = ", ".join(sorted(gt["ids"])[:3]).replace("-", hyphen)

    ok, faithful, _ = run_eval.check_answer(case, gt, answer)

    assert ok and faithful


def test_incorrect_identifier_remains_unmatched_after_hyphen_normalization():
    case = {"type": "compare"}
    gt = {"ids": {"DEMO-C-00001"}}

    ok, faithful, note = run_eval.check_answer(case, gt, "DEMO\u2011C\u201100002")

    assert not ok
    assert not faithful
    assert note == "mentioned 0/1"


def test_saved_responses_are_rescored_without_calling_the_agent(monkeypatch, tmp_path):
    case = CASES["s01"]
    gt = run_eval.ground_truth(case)
    response = ", ".join(sorted(gt["ids"])[:3]).replace("-", "\u2011")
    saved = {
        "summary": {
            "mode": "llm", "provider": "openai", "model": "test-model", "cases": 1,
            "errors": 0, "pass_rate": 0, "tool_acc": 100, "args_acc": 100,
            "answer_acc": 0, "faithfulness": 0, "by_type": {}, "by_lang": {},
        },
        "rows": [{
            "id": "s01", "lang": "ru", "type": "search", "question": case["question"],
            "tool": True, "args": True, "answer": False, "faithful": False, "pass": False,
            "note": "old score", "error": False, "provider": "openai", "response": response,
        }],
    }
    (tmp_path / "llm.json").write_text(json.dumps(saved), encoding="utf-8")
    monkeypatch.setattr(run_eval.agent_mod, "chat", lambda *_: pytest.fail("agent must not be called"))

    summary = run_eval.rescore_saved("llm", tmp_path)
    rescored = json.loads((tmp_path / "llm.json").read_text(encoding="utf-8"))

    assert summary["pass_rate"] == 100
    assert rescored["rows"][0]["answer"]
    assert rescored["rows"][0]["pass"]


def test_analytics_numbers_with_separators():
    case = CASES["a02"]
    gt = run_eval.ground_truth(case)
    answer = f"Экономия составила {str(gt['savings_pct']).replace('.', ',')} %"
    ok, _, _ = run_eval.check_answer(case, gt, answer)
    assert ok


def test_args_check():
    assert run_eval.check_args({"min_amount": 3e8}, {"min_amount": 300_000_000})
    assert not run_eval.check_args({"region": "Астана"}, {"region": "Алматы"})
    assert run_eval.check_args({"contract_ids": [1, 2]}, {"contract_ids": [2, 1]})


def test_args_check_rejects_missing_and_out_of_tolerance_values():
    assert not run_eval.check_args({"region": "Алматы"}, None)
    assert not run_eval.check_args({"min_amount": 1_000}, {"min_amount": 1_011})
    assert not run_eval.check_args({"contract_ids": [1, 2]}, {"contract_ids": [1]})


def test_compare_answer_requires_every_expected_contract():
    case = {"type": "compare"}
    ground_truth = {"ids": {"DEMO-C-00001", "DEMO-C-00002"}}

    ok, faithful, note = run_eval.check_answer(case, ground_truth, "DEMO-C-00001")

    assert not ok
    assert faithful
    assert note == "mentioned 1/2"


def test_analytics_answer_requires_every_requested_fact():
    case = {"type": "analytics", "facts": ["contracts_count", "savings_pct"]}
    ground_truth = {"contracts_count": "12", "savings_pct": 8.5}

    ok, faithful, note = run_eval.check_answer(case, ground_truth, "12 contracts")

    assert not ok
    assert faithful
    assert note == "contracts_count=ok, savings_pct=miss"


def test_eval_records_agent_errors_and_continues(monkeypatch, tmp_path):
    def fail_fallback(_question):
        raise RuntimeError("simulated offline failure")

    monkeypatch.setattr(run_eval.agent_mod, "_fallback", fail_fallback)

    summary = run_eval.run("fallback", tmp_path)
    results = json.loads((tmp_path / "fallback.json").read_text(encoding="utf-8"))

    assert summary["cases"] == len(CASES)
    assert summary["pass_rate"] == 0
    assert len(results["rows"]) == len(CASES)
    assert all(row["response"] == "ERROR: simulated offline failure" for row in results["rows"])
def test_unicode_dashes_and_spaces_are_normalised():
    # LLMs print DEMO‑C‑00041 with U+2011 and 1 234 with U+202F
    case = CASES["c01"]
    gt = run_eval.ground_truth(case)
    answer = run_eval.norm("DEMO‑C‑00002 и DEMO–C–00006")
    ok, faithful, _ = run_eval.check_answer(case, gt, answer)
    assert ok and faithful
    assert "1234567" in run_eval.numbers_in(run_eval.norm("1 234 567 ₸"))


def test_s02_gold_contains_only_security_tenders():
    # regression: the stem "охран" also matched "здравоохранения" in customer names
    gt = run_eval.ground_truth(CASES["s02"])
    src = run_eval.SRC
    subjects = {t["subject"] for t in src.tenders if t["number"] in gt["ids"]}
    assert subjects == {"Услуги охраны"}
