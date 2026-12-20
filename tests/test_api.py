import os

os.environ["DATA_SOURCE"] = "mock"
os.environ["ANTHROPIC_API_KEY"] = ""
os.environ["GEMINI_API_KEY"] = ""
os.environ["GROQ_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["data_source"] == "mock"


def test_search_tenders_filters():
    rows = client.get("/api/tenders", params={"category": "Работы", "limit": 50}).json()
    assert rows and all(t["category"] == "Работы" for t in rows)


def test_search_result_limits():
    tenders = client.get("/api/tenders", params={"limit": 2}).json()
    contracts = client.get("/api/contracts", params={"limit": 2}).json()
    assert len(tenders) == 2
    assert len(contracts) == 2


def test_search_rejects_invalid_inputs():
    assert client.get("/api/tenders", params={"limit": 201}).status_code == 422
    assert client.get("/api/contracts", params={"min_amount": "not-a-number"}).status_code == 422


def test_search_by_amount():
    rows = client.get("/api/contracts", params={"min_amount": 100_000_000}).json()
    assert all(c["amount"] >= 100_000_000 for c in rows)


def test_tender_details_and_not_found():
    rows = client.get("/api/tenders", params={"limit": 1}).json()
    detail = client.get(f"/api/tenders/{rows[0]['id']}")
    assert detail.status_code == 200
    assert detail.json()["id"] == rows[0]["id"]
    assert client.get("/api/tenders/1").status_code == 404


def test_tender_details_reject_invalid_id():
    assert client.get("/api/tenders/not-an-integer").status_code == 422


def test_contract_details_and_compare():
    rows = client.get("/api/contracts", params={"limit": 3}).json()
    assert len(rows) == 3
    detail = client.get(f"/api/contracts/{rows[0]['id']}").json()
    assert "risk_flags" in detail
    ids = ",".join(str(c["id"]) for c in rows)
    cmp = client.get("/api/compare", params={"ids": ids}).json()
    assert len(cmp["items"]) == 3 and cmp["insights"]


def test_analytics():
    d = client.get("/api/analytics").json()
    assert d["tenders"]["count"] > 0
    assert 0 <= d["contracts"]["savings_pct"] <= 100


def test_agent_fallback():
    r = client.post("/api/agent/chat", json={"message": "Найди тендеры на ремонт в Алматы"}).json()
    assert r["mode"] == "fallback" and r["answer"]


def test_not_found():
    assert client.get("/api/contracts/1").status_code == 404


def _contracts(limit=200):
    return client.get("/api/contracts", params={"limit": limit}).json()


def test_contract_list_has_risk_flags():
    rows = _contracts()
    assert all("risk_flags" in c for c in rows)
    assert any(c["risk_flags"] for c in rows)


def test_contract_card():
    row = _contracts(1)[0]
    card = client.get(f"/api/contracts/{row['id']}").json()
    assert card["number"] == row["number"]
    assert card["tender"]["id"] == card["tender_id"]
    if card["planned_amount"]:
        assert card["savings"] == card["planned_amount"] - card["amount"]
    # demo data has no page on goszakup.gov.kz
    assert card["source_url"] is None


def test_contract_card_explains_every_flag():
    for row in _contracts():
        if not row["risk_flags"]:
            continue
        card = client.get(f"/api/contracts/{row['id']}").json()
        assert [f["title"] for f in card["risk_details"]] == card["risk_flags"]
        assert all(f["explanation"] for f in card["risk_details"])


def test_risk_flags_are_neutral():
    from app.services.analytics import RISK_RULES
    text = " ".join(t + " " + e for t, e, _ in RISK_RULES.values()).lower()
    assert not any(w in text for w in ("коррупц", "мошенн", "нарушител"))


def test_search_rejects_non_positive_limit():
    # limit=-5 used to slice rows[:-5] and return almost everything
    assert client.get("/api/tenders", params={"limit": -5}).status_code == 422
    assert client.get("/api/contracts", params={"limit": 0}).status_code == 422
