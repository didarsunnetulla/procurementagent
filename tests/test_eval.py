"""Tests for the evaluation harness itself: a correct answer must pass,
a hallucinated record number must be caught."""
import json
import sys
from pathlib import Path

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
