from statistics import mean

from app.models import Contract
from app.services.analytics import risk_flags

FIELDS = ["number", "title", "customer_name", "supplier_name", "region", "method",
          "planned_amount", "amount", "sign_date", "status"]


def compare_contracts(contracts: list[Contract]) -> dict:
    if not contracts:
        return {"items": [], "insights": ["Договоры не найдены"]}
    rows = []
    for c in contracts:
        row = {f: getattr(c, f) for f in FIELDS}
        row["id"] = c.id
        row["savings_pct"] = (round((c.planned_amount - c.amount) / c.planned_amount * 100, 2)
                              if c.planned_amount else None)
        row["risk_flags"] = risk_flags(c)
        rows.append(row)

    amounts = [c.amount for c in contracts]
    avg = mean(amounts)
    cheapest = min(contracts, key=lambda c: c.amount)
    priciest = max(contracts, key=lambda c: c.amount)
    insights = [
        f"Средняя сумма: {avg:,.0f} ₸".replace(",", " "),
        f"Минимальная: {cheapest.number} — {cheapest.amount:,.0f} ₸".replace(",", " "),
        f"Максимальная: {priciest.number} — {priciest.amount:,.0f} ₸".replace(",", " "),
    ]
    if cheapest.amount:
        insights.append(f"Разброс цен: x{priciest.amount / cheapest.amount:.1f}")
    same_supplier = {c.supplier_bin for c in contracts}
    if len(contracts) > 1 and len(same_supplier) == 1:
        insights.append("Все договоры заключены с одним поставщиком")
    return {"items": rows, "insights": insights}
