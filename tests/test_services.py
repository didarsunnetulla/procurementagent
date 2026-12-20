from app.models import Contract, Tender
from app.services.analytics import contracts_summary, risk_flags, tenders_summary
from app.services.compare import compare_contracts


def test_tenders_summary_calculates_totals_median_and_breakdowns():
    tenders = [
        Tender(id=1, number="T-1", title="Road repair", amount=100,
               region="North", category="Goods", method="Open",
               status="Published", customer_name="Buyer A"),
        Tender(id=2, number="T-2", title="Equipment", amount=300,
               region="North", category="Services", method="Open",
               customer_name="Buyer B"),
        Tender(id=3, number="T-3", title="Materials", amount=200,
               region="South", category="Goods", method="Direct",
               status="Published"),
        Tender(id=4, number="T-4", title="Construction", amount=400,
               region="North", method="Open", status="Cancelled",
               customer_name="Buyer A"),
    ]

    summary = tenders_summary(tenders)

    assert summary["count"] == 4
    assert summary["total_amount"] == 1_000
    assert summary["median_amount"] == 250
    assert summary["by_region"] == [
        {"name": "North", "count": 3, "amount": 800},
        {"name": "South", "count": 1, "amount": 200},
    ]
    assert summary["by_category"] == [
        {"name": "—", "count": 1, "amount": 400},
        {"name": "Goods", "count": 2, "amount": 300},
        {"name": "Services", "count": 1, "amount": 300},
    ]
    assert summary["by_status"] == {"Published": 2, "—": 1, "Cancelled": 1}
    assert summary["top_customers"] == [
        {"name": "Buyer A", "count": 2, "amount": 500},
        {"name": "Buyer B", "count": 1, "amount": 300},
        {"name": "—", "count": 1, "amount": 200},
    ]


def test_tenders_summary_handles_empty_dataset():
    assert tenders_summary([]) == {
        "count": 0,
        "total_amount": 0,
        "median_amount": 0,
        "by_region": [],
        "by_category": [],
        "by_method": [],
        "by_status": {},
        "top_customers": [],
    }


def test_contracts_summary_calculates_savings_supplier_hhi_and_single_source_share():
    contracts = [
        Contract(id=1, number="C-1", amount=600, planned_amount=700,
                 supplier_name="Supplier A", supplier_bin="A",
                 method="Из одного источника", status="Подписан"),
        Contract(id=2, number="C-2", amount=300, planned_amount=None,
                 supplier_name="Supplier A", supplier_bin="A",
                 method="Конкурс"),
        Contract(id=3, number="C-3", amount=100, planned_amount=200,
                 supplier_name="Supplier B", supplier_bin="B",
                 method="Из одного источника путем запроса ценовых предложений",
                 status="Расторгнут"),
    ]

    summary = contracts_summary(contracts)

    assert summary["count"] == 3
    assert summary["total_amount"] == 1_000
    assert summary["planned_amount"] == 1_200
    assert summary["savings"] == 200
    assert summary["savings_pct"] == 16.67
    assert summary["supplier_hhi"] == 8_200
    assert summary["single_source_share_pct"] == 66.7
    assert summary["top_suppliers"] == [
        {"name": "Supplier A", "count": 2, "amount": 900},
        {"name": "Supplier B", "count": 1, "amount": 100},
    ]
    assert summary["by_status"] == {"Подписан": 1, "—": 1, "Расторгнут": 1}


def test_contracts_summary_handles_empty_and_zero_value_contracts():
    assert contracts_summary([]) == {
        "count": 0,
        "total_amount": 0,
        "planned_amount": 0,
        "savings": 0,
        "savings_pct": 0,
        "top_suppliers": [],
        "supplier_hhi": 0,
        "single_source_share_pct": 0,
        "by_status": {},
    }

    zero_contract = Contract(
        id=1, number="C-0", amount=0, planned_amount=0,
        supplier_name="Supplier Z", supplier_bin="Z",
    )
    summary = contracts_summary([zero_contract])
    assert summary["planned_amount"] == 0
    assert summary["savings_pct"] == 0
    assert summary["supplier_hhi"] == 0


def test_risk_flags_cover_threshold_and_optional_values():
    at_threshold = Contract(
        id=1, number="C-1", amount=995, planned_amount=1_000,
        method="Из одного источника", status="Расторгнут",
    )
    below_threshold = Contract(
        id=2, number="C-2", amount=994.99, planned_amount=1_000,
    )
    without_plan = Contract(id=3, number="C-3", amount=100)
    zero_plan = Contract(id=4, number="C-4", amount=0, planned_amount=0)

    assert risk_flags(at_threshold) == [
        "Закупка из одного источника",
        "Цена договора почти равна плановой (нет экономии)",
        "Договор расторгнут",
    ]
    assert risk_flags(below_threshold) == []
    assert risk_flags(without_plan) == []
    assert risk_flags(zero_plan) == []


def test_compare_contracts_calculates_savings_price_range_and_supplier_insight():
    contracts = [
        Contract(id=1, number="C-1", amount=200, planned_amount=250,
                 supplier_name="Supplier A", supplier_bin="A",
                 method="Из одного источника"),
        Contract(id=2, number="C-2", amount=100, planned_amount=None,
                 supplier_name="Supplier A", supplier_bin="A"),
        Contract(id=3, number="C-3", amount=400, planned_amount=500,
                 supplier_name="Supplier A", supplier_bin="A"),
    ]

    result = compare_contracts(contracts)

    assert [item["savings_pct"] for item in result["items"]] == [20.0, None, 20.0]
    assert result["items"][0]["risk_flags"] == ["Закупка из одного источника"]
    assert result["insights"] == [
        "Средняя сумма: 233 ₸",
        "Минимальная: C-2 — 100 ₸",
        "Максимальная: C-3 — 400 ₸",
        "Разброс цен: x4.0",
        "Все договоры заключены с одним поставщиком",
    ]


def test_compare_contracts_handles_empty_input_and_zero_cheapest_amount():
    assert compare_contracts([]) == {
        "items": [],
        "insights": ["Договоры не найдены"],
    }

    result = compare_contracts([
        Contract(id=1, number="C-0", amount=0, planned_amount=100,
                 supplier_bin="A"),
        Contract(id=2, number="C-1", amount=100, planned_amount=100,
                 supplier_bin="B"),
    ])
    assert "Разброс цен: x" not in " ".join(result["insights"])