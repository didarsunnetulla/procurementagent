"""Analytics over tenders and contracts: totals, breakdowns, savings, concentration."""
from collections import Counter, defaultdict
from statistics import median

from app.models import Contract, Tender


def _group_sum(items, key) -> list[dict]:
    agg: dict[str, dict] = defaultdict(lambda: {"count": 0, "amount": 0.0})
    for it in items:
        k = getattr(it, key) or "—"
        agg[k]["count"] += 1
        agg[k]["amount"] += it.amount
    return sorted(({"name": k, **v} for k, v in agg.items()), key=lambda r: r["amount"], reverse=True)


def tenders_summary(tenders: list[Tender]) -> dict:
    amounts = [t.amount for t in tenders]
    return {
        "count": len(tenders),
        "total_amount": sum(amounts),
        "median_amount": median(amounts) if amounts else 0,
        "by_region": _group_sum(tenders, "region"),
        "by_category": _group_sum(tenders, "category"),
        "by_method": _group_sum(tenders, "method"),
        "by_status": dict(Counter(t.status or "—" for t in tenders)),
        "top_customers": _group_sum(tenders, "customer_name")[:5],
    }


def contracts_summary(contracts: list[Contract]) -> dict:
    total = sum(c.amount for c in contracts)
    planned = sum(c.planned_amount or c.amount for c in contracts)
    suppliers = _group_sum(contracts, "supplier_name")
    # Herfindahl–Hirschman index of supplier concentration (0..10000)
    hhi = sum((s["amount"] / total * 100) ** 2 for s in suppliers) if total else 0
    single_source = [c for c in contracts if (c.method or "").startswith("Из одного")]
    return {
        "count": len(contracts),
        "total_amount": total,
        "planned_amount": planned,
        "savings": planned - total,
        "savings_pct": round((planned - total) / planned * 100, 2) if planned else 0,
        "top_suppliers": suppliers[:10],
        "supplier_hhi": round(hhi),
        "single_source_share_pct": round(len(single_source) / len(contracts) * 100, 1) if contracts else 0,
        "by_status": dict(Counter(c.status or "—" for c in contracts)),
    }


# Each flag: code, short title and a neutral explanation of why it is worth a look.
RISK_RULES = {
    "single_source": (
        "Закупка из одного источника",
        "Договор заключён без конкурса. Это законно в ряде случаев, но цену не с кем сравнить, "
        "поэтому стоит проверить основание для такого способа.",
    ),
    "no_savings": (
        "Цена договора почти равна плановой (нет экономии)",
        "Сумма договора отличается от плановой меньше чем на 0,5%. При конкуренции цена обычно снижается.",
    ),
    "terminated": (
        "Договор расторгнут",
        "Договор прекращён досрочно. Стоит посмотреть причину и было ли исполнение до расторжения.",
    ),
}


def risk_flag_details(contract: Contract) -> list[dict]:
    """Simple, explainable red flags. Not an accusation — a prompt for review."""
    codes = []
    if (contract.method or "").startswith("Из одного"):
        codes.append("single_source")
    if contract.planned_amount and contract.amount >= contract.planned_amount * 0.995:
        codes.append("no_savings")
    if contract.status == "Расторгнут":
        codes.append("terminated")
    return [{"code": c, "title": RISK_RULES[c][0], "explanation": RISK_RULES[c][1]} for c in codes]


def risk_flags(contract: Contract) -> list[str]:
    return [f["title"] for f in risk_flag_details(contract)]


def contract_savings(contract: Contract) -> dict:
    """Savings against the planned amount, or None when the plan is unknown."""
    if not contract.planned_amount:
        return {"savings": None, "savings_pct": None}
    diff = contract.planned_amount - contract.amount
    return {"savings": diff, "savings_pct": round(diff / contract.planned_amount * 100, 2)}
