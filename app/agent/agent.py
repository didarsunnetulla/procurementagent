"""Procurement Agent: an LLM with tool use over procurement data.

With ANTHROPIC_API_KEY set, Claude decides which tools to call and writes the
answer. Without a key, a small rule-based fallback keeps the demo working.
"""
import json
import re

from app.agent.tools import TOOL_SPECS, run_tool
from app.config import get_settings
from app.models import ChatRequest

SYSTEM_PROMPT = """Ты — Procurement Agent, ИИ-аналитик государственных закупок Республики Казахстан.
Помогаешь бизнесу, исследователям и гражданам находить тендеры и разбираться в договорах.

Правила:
- Всегда опирайся на данные из инструментов, не выдумывай номера, суммы и БИН.
- Суммы указывай в тенге (₸) с разделителями разрядов.
- Отвечай на языке пользователя (русский, казахский или английский).
- Риск-флаги — это повод для проверки, а не обвинение. Формулируй нейтрально.
- Если данных недостаточно, скажи об этом и предложи, как уточнить запрос.
- Ответ: короткий вывод, затем таблица или список ключевых записей (номер, заказчик, сумма, дата)."""


def chat(req: ChatRequest) -> dict:
    settings = get_settings()
    if not settings.anthropic_api_key:
        return _fallback(req.message)

    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    messages = [{"role": m.role, "content": m.content} for m in req.history]
    messages.append({"role": "user", "content": req.message})
    trace = []

    for _ in range(settings.agent_max_steps):
        resp = client.messages.create(
            model=settings.llm_model, max_tokens=2048, system=SYSTEM_PROMPT,
            tools=TOOL_SPECS, messages=messages,
        )
        messages.append({"role": "assistant", "content": resp.content})
        if resp.stop_reason != "tool_use":
            text = "".join(b.text for b in resp.content if b.type == "text")
            return {"answer": text, "trace": trace, "mode": "llm"}

        results = []
        for block in resp.content:
            if block.type == "tool_use":
                out = run_tool(block.name, block.input)
                trace.append({"tool": block.name, "input": block.input})
                results.append({"type": "tool_result", "tool_use_id": block.id,
                                "content": json.dumps(out, ensure_ascii=False, default=str)[:30_000]})
        messages.append({"role": "user", "content": results})

    return {"answer": "Не удалось завершить анализ за отведённое число шагов. Уточните запрос.",
            "trace": trace, "mode": "llm"}


# ---------------------------------------------------------------------------
# Rule-based fallback (no API key)
# ---------------------------------------------------------------------------
_REGIONS = ["Астана", "Алматы", "Шымкент", "Караганд", "Актюб", "Атырау", "ВКО", "Павлодар",
            "Костанай", "Мангистау"]
_CATS = {"товар": "Товары", "работ": "Работы", "услуг": "Услуги"}


def _m(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ") + " ₸"


def _fallback(message: str) -> dict:
    low = message.lower()
    args: dict = {"limit": 10}
    for r in _REGIONS:
        if r.lower() in low:
            args["region"] = r
    for k, v in _CATS.items():
        if k in low:
            args["category"] = v
    m = re.search(r"(?:от|больше|более|свыше)\s*(\d[\d\s]*)\s*(млн|млрд)?", low)
    if m:
        n = float(m.group(1).replace(" ", ""))
        args["min_amount"] = n * {"млн": 1e6, "млрд": 1e9}.get(m.group(2) or "", 1)

    if any(w in low for w in ("аналит", "статист", "сводк", "топ", "экономи")):
        data = run_tool("analytics_summary", args)
        c, t = data["contracts"], data["tenders"]
        lines = [f"Тендеров: {t['count']} на {_m(t['total_amount'])}.",
                 f"Договоров: {c['count']} на {_m(c['total_amount'])}, экономия {c['savings_pct']}%.",
                 "Топ поставщиков:"]
        lines += [f"  • {s['name']} — {_m(s['amount'])} ({s['count']} дог.)" for s in c["top_suppliers"][:5]]
        return {"answer": "\n".join(lines),"trace": [{"tool": "analytics_summary", "input": args}],
                "mode": "fallback"}

    tool = "search_contracts" if "договор" in low or "контракт" in low else "search_tenders"
    words = [w for w in re.findall(r"[а-яёa-z]{4,}", low)
             if w not in {"найди", "найти", "покажи", "тендеры", "тендер", "договоры", "договор",
                          "закупки", "закупка", "контракты", "больше", "более", "свыше", "товары",
                          "работы", "услуги"} and not any(r.lower() in w for r in _REGIONS)]
    if words:
        args["query"] = words[0][:6]  # crude stem
    rows = run_tool(tool, args)
    if not rows and "query" in args:
        args.pop("query")
        rows = run_tool(tool, args)
    if not rows:
        return {"answer": "Ничего не найдено. Попробуйте изменить запрос.", "trace": [], "mode": "fallback"}
    lines = [f"Найдено записей: {len(rows)} (базовый режим — добавьте ANTHROPIC_API_KEY для ИИ-анализа):"]
    for r in rows:
        who = r.get("supplier_name") or r.get("customer_name")
        lines.append(f"  • {r['number']} — {r.get('title')} — {who} — {_m(r['amount'])}")
    return {"answer": "\n".join(lines), "trace": [{"tool": tool, "input": args}], "mode": "fallback"}
