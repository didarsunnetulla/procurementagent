"""Procurement Agent: an LLM with tool use over procurement data.

Two LLM providers are supported (see LLM_PROVIDER in .env.example):
  * gemini    — Google Gemini via the google-genai SDK (GEMINI_API_KEY)
  * anthropic — Claude via the anthropic SDK (ANTHROPIC_API_KEY)
The LLM decides which tools to call; the tools do the counting; the LLM writes
the answer. Without any key, a small rule-based fallback keeps the demo working.
"""
import json
import re
import time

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
- Ответ: короткий вывод, затем таблица или список ключевых записей (номер, заказчик, сумма, дата).
- Номера тендеров и договоров приводи точно так, как они пришли из инструментов.
- Чтобы сравнить договоры, названные по номеру, сначала найди их id через search_contracts (query = номер),
  затем вызови compare_contracts.
- Данные в базе на русском: если вопрос на другом языке, переводи ключевые слова поиска на русский.
- Вопросы о рисках, расторгнутых договорах, закупках из одного источника или без экономии решай через
  find_risk_flags; напоминай, что флаг — повод для проверки, а не вывод о нарушении."""


def _call_tool(name: str, args: dict):
    """Runs a tool for the LLM. A bad argument (e.g. a contract number instead of an id)
    goes back to the model as an error it can fix, instead of failing the whole request."""
    try:
        return run_tool(name, args)
    except (ValueError, TypeError, KeyError) as e:  # pydantic ValidationError is a ValueError
        return {"error": f"invalid arguments for {name}: {e}"}


def _dump(out) -> str:
    return json.dumps(out, ensure_ascii=False, default=str)[:30_000]


def chat(req: ChatRequest) -> dict:
    s = get_settings()
    provider = s.llm_provider
    if provider == "auto":
        provider = ("openai" if s.openai_api_key else "gemini" if s.gemini_api_key
                    else "anthropic" if s.anthropic_api_key else "fallback")
    if provider == "openai" and s.openai_api_key:
        return _chat_openai(req)
    if provider == "gemini" and s.gemini_api_key:
        return _chat_gemini(req)
    if provider == "anthropic" and s.anthropic_api_key:
        return _chat_anthropic(req)
    return _fallback(req.message)


# ---------------------------------------------------------------------------
# OpenAI-compatible APIs: Groq (default, free tier), OpenRouter, OpenAI, ...
# ---------------------------------------------------------------------------
def _openai_call(client, **kw):
    import openai

    for attempt in range(5):
        try:
            return client.chat.completions.create(**kw)
        except (openai.RateLimitError, openai.InternalServerError, openai.APIConnectionError):
            if attempt == 4:
                raise
            time.sleep(15 * (attempt + 1))


def _chat_openai(req: ChatRequest, client=None) -> dict:
    s = get_settings()
    if client is None:
        import openai
        client = openai.OpenAI(api_key=s.openai_api_key, base_url=s.openai_base_url)
    tools = [{"type": "function",
              "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}}
             for t in TOOL_SPECS]
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": m.role, "content": m.content} for m in req.history]
    messages.append({"role": "user", "content": req.message})
    trace = []

    for _ in range(s.agent_max_steps):
        resp = _openai_call(client, model=s.openai_model, messages=messages, tools=tools, temperature=0)
        msg = resp.choices[0].message
        if not msg.tool_calls:
            return {"answer": msg.content or "", "trace": trace, "mode": "llm", "provider": "openai"}
        # rebuild the assistant turn by hand: some providers reject extra fields (e.g. "reasoning")
        messages.append({"role": "assistant", "content": msg.content or "",
                         "tool_calls": [{"id": tc.id, "type": "function",
                                         "function": {"name": tc.function.name,
                                                      "arguments": tc.function.arguments}}
                                        for tc in msg.tool_calls]})
        for tc in msg.tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except json.JSONDecodeError:
                args = {}
            out = _call_tool(tc.function.name, args)
            trace.append({"tool": tc.function.name, "input": args})
            messages.append({"role": "tool", "tool_call_id": tc.id, "content": _dump(out)})

    return {"answer": "Не удалось завершить анализ за отведённое число шагов. Уточните запрос.",
            "trace": trace, "mode": "llm", "provider": "openai"}


# ---------------------------------------------------------------------------
# Google Gemini
# ---------------------------------------------------------------------------
def _gemini_call(client, **kw):
    """generate_content with a simple back-off on rate limits (free tier)."""
    from google.genai import errors

    for attempt in range(5):
        try:
            return client.models.generate_content(**kw)
        except errors.APIError as e:
            if getattr(e, "code", None) in (429, 500, 503) and attempt < 4:
                time.sleep(15 * (attempt + 1))
                continue
            raise


def _chat_gemini(req: ChatRequest, client=None) -> dict:
    from google import genai
    from google.genai import types

    s = get_settings()
    client = client or genai.Client(api_key=s.gemini_api_key)
    tools = [types.Tool(function_declarations=[
        types.FunctionDeclaration(name=t["name"], description=t["description"],
                                  parameters_json_schema=t["input_schema"])
        for t in TOOL_SPECS])]
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT, tools=tools, temperature=0,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True))
    contents = [types.Content(role="model" if m.role == "assistant" else "user",
                              parts=[types.Part(text=m.content)]) for m in req.history]
    contents.append(types.Content(role="user", parts=[types.Part(text=req.message)]))
    trace = []

    for _ in range(s.agent_max_steps):
        resp = _gemini_call(client, model=s.gemini_model, contents=contents, config=config)
        calls = resp.function_calls or []
        if not calls:
            return {"answer": resp.text or "", "trace": trace, "mode": "llm", "provider": "gemini"}
        contents.append(resp.candidates[0].content)
        parts = []
        for fc in calls:
            args = dict(fc.args or {})
            out = _call_tool(fc.name, args)
            trace.append({"tool": fc.name, "input": args})
            payload = json.loads(json.dumps(out, ensure_ascii=False, default=str))  # plain JSON types
            parts.append(types.Part.from_function_response(name=fc.name, id=fc.id, response={"result": payload}))
        contents.append(types.Content(role="user", parts=parts))

    return {"answer": "Не удалось завершить анализ за отведённое число шагов. Уточните запрос.",
            "trace": trace, "mode": "llm", "provider": "gemini"}


# ---------------------------------------------------------------------------
# Anthropic Claude
# ---------------------------------------------------------------------------
def _chat_anthropic(req: ChatRequest) -> dict:
    settings = get_settings()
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
            return {"answer": text, "trace": trace, "mode": "llm", "provider": "anthropic"}

        results = []
        for block in resp.content:
            if block.type == "tool_use":
                out = _call_tool(block.name, block.input)
                trace.append({"tool": block.name, "input": block.input})
                results.append({"type": "tool_result", "tool_use_id": block.id, "content": _dump(out)})
        messages.append({"role": "user", "content": results})

    return {"answer": "Не удалось завершить анализ за отведённое число шагов. Уточните запрос.",
            "trace": trace, "mode": "llm", "provider": "anthropic"}


# ---------------------------------------------------------------------------
# Rule-based fallback (no API key)
# ---------------------------------------------------------------------------
_REGIONS = ["Астана", "Алматы", "Шымкент", "Караганд", "Актюб", "Атырау", "ВКО", "Павлодар",
            "Костанай", "Мангистау"]
_CATS = {"товар": "Товары", "работ": "Работы", "услуг": "Услуги"}
_RISK_WORDS = {"single_source": ("одного источника", "одним поставщиком"),
               "no_savings": ("без экономии", "нет экономии"),
               "terminated": ("расторг",)}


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

    flag = next((code for code, words in _RISK_WORDS.items() if any(w in low for w in words)), None)
    if flag or "риск" in low:
        if flag:
            args["flag"] = flag
        data = run_tool("find_risk_flags", args)
        if not data["contracts"]:
            return {"answer": "Договоров с такими риск-флагами не найдено.",
                    "trace": [{"tool": "find_risk_flags", "input": args}], "mode": "fallback"}
        lines = [f"Договоров с риск-флагами: {data['flagged_count']} из {data['checked_contracts']} "
                 "(флаг — повод для проверки, а не вывод о нарушении):"]
        lines += [f"  • {r['number']} — {r['title']} — {r['supplier_name']} — {_m(r['amount'])} — "
                  f"{'; '.join(r['risk_flags'])}" for r in data["contracts"]]
        return {"answer": "\n".join(lines), "trace": [{"tool": "find_risk_flags", "input": args}],
                "mode": "fallback"}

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
    lines = [f"Найдено записей: {len(rows)} (базовый режим — добавьте GROQ_API_KEY для ИИ-анализа):"]
    for r in rows:
        who = r.get("supplier_name") or r.get("customer_name")
        lines.append(f"  • {r['number']} — {r.get('title')} — {who} — {_m(r['amount'])}")
    return {"answer": "\n".join(lines), "trace": [{"tool": tool, "input": args}], "mode": "fallback"}
