"""Tools the AI agent can call. Each returns JSON-serialisable data."""
from typing import Any

from app.goszakup import get_source
from app.models import SearchFilters
from app.services.analytics import RISK_RULES, contracts_summary, risk_flags, risk_review, tenders_summary
from app.services.compare import compare_contracts

_FILTER_PROPS = {
    "query": {"type": "string", "description": "Ключевые слова, например 'ремонт школы'"},
    "region": {"type": "string", "description": "Регион, например 'Алматы'"},
    "category": {"type": "string", "enum": ["Товары", "Работы", "Услуги"]},
    "status": {"type": "string"},
    "method": {"type": "string", "description": "Способ закупки"},
    "customer_bin": {"type": "string", "description": "БИН заказчика"},
    "supplier_bin": {"type": "string", "description": "БИН/ИИН поставщика"},
    "min_amount": {"type": "number", "description": "Мин. сумма, ₸"},
    "max_amount": {"type": "number", "description": "Макс. сумма, ₸"},
    "date_from": {"type": "string", "description": "YYYY-MM-DD"},
    "date_to": {"type": "string", "description": "YYYY-MM-DD"},
    "limit": {"type": "integer", "default": 10},
}

TOOL_SPECS: list[dict[str, Any]] = [
    {"name": "search_tenders",
     "description": "Поиск объявлений о госзакупках (тендеров) по фильтрам.",
     "input_schema": {"type": "object", "properties": _FILTER_PROPS}},
    {"name": "search_contracts",
     "description": "Поиск заключённых договоров госзакупок по фильтрам.",
     "input_schema": {"type": "object", "properties": _FILTER_PROPS}},
    {"name": "get_contract",
     "description": "Подробная информация по договору по его id.",
     "input_schema": {"type": "object", "properties": {"contract_id": {"type": "integer"}},
                      "required": ["contract_id"]}},
    {"name": "compare_contracts",
     "description": "Сравнить несколько договоров (суммы, экономия, риск-флаги).",
     "input_schema": {"type": "object",
                      "properties": {"contract_ids": {"type": "array", "items": {"type": "integer"}}},
                      "required": ["contract_ids"]}},
    {"name": "analytics_summary",
     "description": "Сводная аналитика: суммы, разбивки по регионам/категориям, топ поставщиков, "
                    "экономия, концентрация рынка. Принимает те же фильтры, что и поиск.",
     "input_schema": {"type": "object", "properties": _FILTER_PROPS}},
    {"name": "find_risk_flags",
     "description": "Найти договоры с риск-флагами (закупка из одного источника, нет экономии от плановой "
                    "цены, договор расторгнут) и посчитать их по видам флагов. Принимает те же фильтры, "
                    "что и поиск, и необязательный flag — вид флага. Флаг — повод для проверки, не нарушение.",
     "input_schema": {"type": "object",
                      "properties": {**_FILTER_PROPS,
                                     "flag": {"type": "string", "enum": list(RISK_RULES),
                                              "description": "single_source — из одного источника; "
                                                             "no_savings — нет экономии; terminated — расторгнут"}}}},
]


def _filters(args: dict) -> SearchFilters:
    return SearchFilters(**{k: v for k, v in args.items() if k in SearchFilters.model_fields})


def run_tool(name: str, args: dict) -> Any:
    src = get_source()
    if name == "search_tenders":
        return [t.model_dump() for t in src.search_tenders(_filters(args))]
    if name == "search_contracts":
        return [c.model_dump() for c in src.search_contracts(_filters(args))]
    if name == "get_contract":
        c = src.get_contract(int(args["contract_id"]))
        return {**c.model_dump(), "risk_flags": risk_flags(c)} if c else {"error": "not found"}
    if name == "compare_contracts":
        items = [src.get_contract(int(i)) for i in args.get("contract_ids", [])]
        return compare_contracts([c for c in items if c])
    if name == "analytics_summary":
        f = _filters(args)
        f.limit = 10_000
        return {"tenders": tenders_summary(src.search_tenders(f)),
                "contracts": contracts_summary(src.search_contracts(f))}
    if name == "find_risk_flags":
        f = _filters(args)
        limit, f.limit = f.limit if "limit" in args else 20, 10_000
        flag = args.get("flag") if args.get("flag") in RISK_RULES else None
        return risk_review(src.search_contracts(f), flag=flag, limit=limit)
    return {"error": f"unknown tool {name}"}
