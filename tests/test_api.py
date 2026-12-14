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
