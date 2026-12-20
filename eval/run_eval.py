"""Evaluation of the AI agent on a fixed test set (eval/cases.json).

Runs on the demo dataset, so the ground truth is computed exactly from
data/sample_data.json. For every case we measure:

  tool      - the agent called the expected tool
  args      - the key filters passed to that tool are correct
  answer    - the answer contains the facts from the ground truth
              (search, risk: at least min(3, N) correct record numbers;
               analytics: the requested figures; compare: all contracts)
  faithful  - the answer mentions no record numbers outside the ground truth
              (i.e. no hallucinated tenders/contracts)

A case passes when tool, answer and faithful are all true.

Usage:
  python eval/run_eval.py --mode fallback      # rule-based baseline, no key needed
  python eval/run_eval.py --rescore llm        # re-check saved answers (no API calls)
  python eval/run_eval.py --mode llm           # LLM agent: GROQ_API_KEY, GEMINI_API_KEY or ANTHROPIC_API_KEY
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ["DATA_SOURCE"] = "mock"

from app.agent import agent as agent_mod  # noqa: E402
from app.goszakup.mock import MockSource  # noqa: E402
from app.models import ChatRequest, SearchFilters  # noqa: E402
from app.services.analytics import contracts_summary, risk_flag_codes, tenders_summary  # noqa: E402

SRC = MockSource()
ID_RE = re.compile(r"DEMO-(?:C-\d{5}|\d{4}-\d{5}-1)")


_DASHES = dict.fromkeys(map(ord, "\u2010\u2011\u2012\u2013\u2014\u2015\u2212"), "-")
_SPACES = dict.fromkeys(map(ord, "\u00a0\u2007\u202f"), " ")


def norm(text: str) -> str:
    """LLMs often print numbers with non-breaking hyphens/spaces (e.g. DEMO\u2011C\u201100041);
    map them to plain ASCII so record numbers and amounts can be matched."""
    return text.translate(_DASHES).translate(_SPACES)


def numbers_in(text: str) -> set[str]:
    """All numbers in text with thousand separators removed, e.g. '1 234' -> '1234'."""
    t = re.sub(r"(?<=\d)[ ,](?=\d{3}\b)", "", norm(text))
    return set(re.findall(r"\d+(?:[.,]\d+)?", t))


def ground_truth(case: dict) -> dict:
    g = case["gold"]
    if case["type"] == "compare":
        items = [SRC.get_contract(i) for i in g["contract_ids"]]
        return {"ids": {c.number for c in items}}
    if case["type"] == "risk":
        f = SearchFilters(**{k: v for k, v in g.items() if k != "flag"}, limit=10_000)
        return {"ids": {c.number for c in SRC.search_contracts(f) if g["flag"] in risk_flag_codes(c)}}
    f = SearchFilters(**{**g, "limit": 10_000})
    if case["type"] == "search":
        rows = SRC.search_tenders(f) if case["tool"] == "search_tenders" else SRC.search_contracts(f)
        return {"ids": {r.number for r in rows}}
    t = tenders_summary(SRC.search_tenders(f))
    c = contracts_summary(SRC.search_contracts(f))
    top = c["top_suppliers"][0]["name"] if c["top_suppliers"] else ""
    return {
        "ids": set(),
        "top_supplier": re.sub(r"^(ТОО|ИП)\s*«|\s*\(демо\)»?$|»$", "", top).strip(),
        "contracts_count": str(c["count"]),
        "tenders_count": str(t["count"]),
        "savings_pct": round(c["savings_pct"], 1),
    }


def check_args(expected: dict, called: dict | None) -> bool:
    if called is None:
        return False
    for k, v in expected.items():
        got = called.get(k)
        if got is None:
            return False
        if k in ("min_amount", "max_amount"):
            if abs(float(got) - v) > v * 0.01:
                return False
        elif k == "contract_ids":
            if {int(x) for x in got} != set(v):
                return False
        elif str(v).lower()[:6] not in str(got).lower():
            return False
    return True


def check_answer(case: dict, gt: dict, answer: str) -> tuple[bool, bool, str]:
    mentioned = set(ID_RE.findall(norm(answer)))
    faithful = mentioned <= gt["ids"] if case["type"] != "analytics" else True
    if case["type"] == "compare":
        return gt["ids"] <= mentioned, faithful, f"mentioned {len(mentioned & gt['ids'])}/{len(gt['ids'])}"
    if case["type"] in ("search", "risk"):
        need = min(3, len(gt["ids"]))
        hit = len(mentioned & gt["ids"])
        if need == 0:
            ok = not mentioned
        else:
            ok = hit >= need
        return ok, faithful, f"correct ids {hit}, gold {len(gt['ids'])}, wrong {len(mentioned - gt['ids'])}"
    nums = numbers_in(answer)
    oks, notes = [], []
    for fact in case["facts"]:
        if fact == "top_supplier":
            ok = gt["top_supplier"].lower() in answer.lower()
        elif fact == "savings_pct":
            p = gt["savings_pct"]
            ok = any(abs(float(n.replace(",", ".")) - p) <= 0.15 for n in nums if re.match(r"^\d+([.,]\d+)?$", n))
        else:
            ok = gt[fact] in nums
        oks.append(ok)
        notes.append(f"{fact}={'ok' if ok else 'miss'}")
    return all(oks), True, ", ".join(notes)


def _rate(rows: list[dict], key: str, subset=None) -> float | None:
    selected = [row for row in rows if subset is None or subset(row)]
    return round(100 * sum(row[key] for row in selected) / len(selected), 1) if selected else None


def _write_results(mode: str, out_dir: Path, summary: dict, rows: list[dict]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{mode}.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=1), encoding="utf-8",
    )
    md = [f"# Evaluation results: `{mode}`", "",
          f"Provider: {summary['provider']} {summary['model']}".rstrip(), "",
          *([f"**⚠ {summary['errors']} of {summary['cases']} requests failed with an API error "
             f"(see llm.json) — these are not agent mistakes.**", ""] if summary["errors"] else []),
          f"Cases: {summary['cases']} · **Pass rate: {summary['pass_rate']}%** · tool {summary['tool_acc']}% · "
          f"args {summary['args_acc']}% · answer {summary['answer_acc']}% · faithfulness {summary['faithfulness']}%", "",
          f"By type: {summary['by_type']}  ", f"By language: {summary['by_lang']}", "",
          "| id | lang | question | tool | args | answer | faithful | note |", "|---|---|---|---|---|---|---|---|"]
    mark = lambda value: "✅" if value else "❌"  # noqa: E731
    for row in rows:
        md.append(f"| {row['id']} | {row['lang']} | {row['question']} | {mark(row['tool'])} | {mark(row['args'])} | "
                  f"{mark(row['answer'])} | {mark(row['faithful'])} | {row['note']} |")
    (out_dir / f"{mode}.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def run(mode: str, out_dir: Path, rescore: bool = False) -> dict:
    cases = json.loads((ROOT / "eval" / "cases.json").read_text(encoding="utf-8"))
    saved = {}
    if rescore:  # replay answers stored by an earlier run instead of calling the model
        prev = json.loads((out_dir / f"{mode}.json").read_text(encoding="utf-8"))
        saved = {r["id"]: r for r in prev["rows"]}
        prev_summary = prev["summary"]
        cases_by_id = {case["id"]: case for case in cases}
        cases = [cases_by_id[case_id] for case_id in saved]
    if rescore:
        def ask(q, _by_q={r["question"]: r for r in saved.values()}):
            r = _by_q[q]
            return {"answer": r["response"], "provider": r.get("provider"), "error": r.get("error", False),
                    "trace": r.get("trace") or [{"tool": t, "input": None} for t in r.get("tools_called", [])],
                    "_seconds": r.get("seconds", 0)}
    elif mode == "fallback":
        ask = lambda q: agent_mod._fallback(q)  # noqa: E731
    else:
        from app.config import get_settings
        st = get_settings()
        if not (st.openai_api_key or st.gemini_api_key or st.anthropic_api_key):
            sys.exit("Set GROQ_API_KEY, GEMINI_API_KEY or ANTHROPIC_API_KEY (env or .env)")

        def ask(q):
            res = agent_mod.chat(ChatRequest(message=q))
            time.sleep(float(os.environ.get("EVAL_PAUSE", "4")))  # stay under free-tier rate limits
            return res

    rows = []
    for case in cases:
        if rescore and case["id"] not in saved:  # case added after that run: nothing to re-check
            continue
        gt = ground_truth(case)
        t0 = time.time()
        try:
            res = ask(case["question"])
        except Exception as e:  # keep evaluating other cases
            res = {"answer": f"ERROR: {e}", "trace": [], "error": True}
        dt = res.get("_seconds", time.time() - t0)
        tools = [s["tool"] for s in res.get("trace", [])]
        called = next((s["input"] for s in res.get("trace", []) if s["tool"] == case["tool"]), None)
        tool_ok = case["tool"] in tools
        if rescore and not saved[case["id"]].get("trace") and not saved[case["id"]].get("tools_called"):
            tool_ok = saved[case["id"]]["tool"]
        if rescore and not any(st.get("input") is not None for st in saved[case["id"]].get("trace") or []):
            # older results stored no tool inputs: keep the args verdict computed at run time
            args_ok = saved[case["id"]]["args"]
        else:
            args_ok = check_args(case["check_args"], called) if tool_ok else False
        ans_ok, faithful, note = check_answer(case, gt, norm(res["answer"]))
        provider = res.get("provider", "fallback")
        rows.append({
            "id": case["id"], "lang": case["lang"], "type": case["type"], "question": case["question"],
            "tool": tool_ok, "args": args_ok, "answer": ans_ok, "faithful": faithful,
            "pass": tool_ok and ans_ok and faithful, "note": note, "tools_called": tools,
            "seconds": round(dt, 2), "trace": res.get("trace", []), "provider": provider, "error": bool(res.get("error")), "response": res["answer"],
        })

    providers = sorted({r["provider"] for r in rows if not r["error"]}) or ["(all requests failed)"]
    model = ""
    if rescore:
        model = prev_summary.get("model", "")
    elif mode == "llm":
        from app.config import get_settings
        st = get_settings()
        model = {"openai": st.openai_model, "gemini": st.gemini_model, "anthropic": st.llm_model}.get(
            next(iter(providers)), "")
    summary = {
        "mode": mode, "provider": ",".join(providers), "model": model, "cases": len(rows),
        "errors": sum(r["error"] for r in rows),
        "pass_rate": _rate(rows, "pass"), "tool_acc": _rate(rows, "tool"), "args_acc": _rate(rows, "args"),
        "answer_acc": _rate(rows, "answer"), "faithfulness": _rate(rows, "faithful"),
        "by_type": {t: _rate(rows, "pass", lambda r, t=t: r["type"] == t) for t in ("search", "analytics", "compare", "risk")},
        "by_lang": {lang: _rate(rows, "pass", lambda r, lang=lang: r["lang"] == lang) for lang in ("ru", "en", "kk")},
    }
    _write_results(mode, out_dir, summary, rows)
    return summary


def rescore_saved(mode: str, out_dir: Path) -> dict:
    """Re-evaluate saved answers without invoking an agent or provider."""
    return run(mode, out_dir, rescore=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["fallback", "llm"], default="fallback")
    p.add_argument("--rescore", choices=["fallback", "llm"], help="re-check saved answers of this mode")
    p.add_argument("--rescore-saved", action="store_true", help="rescore saved responses without API requests")
    a = p.parse_args()
    summary = run(a.rescore or a.mode, ROOT / "eval" / "results", rescore=bool(a.rescore or a.rescore_saved))
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    if summary["errors"] == summary["cases"]:
        sys.exit("All requests failed with API errors — check the key and the provider (see eval/results/llm.json)")
