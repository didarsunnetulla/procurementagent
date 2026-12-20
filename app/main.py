from pathlib import Path
from typing import Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.agent.agent import chat
from app.config import get_settings
from app.goszakup import get_source
from app.models import ChatRequest, SearchFilters
from app.services.analytics import (contract_savings, contracts_summary, risk_flag_details, risk_flags,
                                    tenders_summary)
from app.services.compare import compare_contracts

WEB_DIR = Path(__file__).resolve().parent.parent / "web"

app = FastAPI(
    title="Procurement Agent — AI",
    description="Поиск, анализ и сравнение госзакупок Казахстана с помощью ИИ.",
    version="0.1.0",
)


def _filters(**kw) -> SearchFilters:
    return SearchFilters(**{k: v for k, v in kw.items() if v is not None})


@app.get("/api/health")
def health():
    s = get_settings()
    llm = ("openai" if s.openai_api_key else "gemini" if s.gemini_api_key
           else "anthropic" if s.anthropic_api_key else None) \
        if s.llm_provider == "auto" else (s.llm_provider if s.llm_provider != "fallback" else None)
    return {"status": "ok", "data_source": s.data_source, "llm": llm}


@app.get("/api/tenders")
def search_tenders(q: Optional[str] = None, region: Optional[str] = None, category: Optional[str] = None,
                   status: Optional[str] = None, method: Optional[str] = None,
                   customer_bin: Optional[str] = None, min_amount: Optional[float] = None,
                   max_amount: Optional[float] = None, date_from: Optional[str] = None,
                   date_to: Optional[str] = None, limit: int = Query(20, ge=1, le=200)):
    f = _filters(query=q, region=region, category=category, status=status, method=method,
                 customer_bin=customer_bin, min_amount=min_amount, max_amount=max_amount,
                 date_from=date_from, date_to=date_to, limit=limit)
    return get_source().search_tenders(f)


@app.get("/api/tenders/{tender_id}")
def get_tender(tender_id: int):
    t = get_source().get_tender(tender_id)
    if not t:
        raise HTTPException(404, "Tender not found")
    return t


@app.get("/api/contracts")
def search_contracts(q: Optional[str] = None, region: Optional[str] = None, category: Optional[str] = None,
                     customer_bin: Optional[str] = None, supplier_bin: Optional[str] = None,
                     min_amount: Optional[float] = None, max_amount: Optional[float] = None,
                     date_from: Optional[str] = None, date_to: Optional[str] = None,
                     limit: int = Query(20, ge=1, le=200)):
    f = _filters(query=q, region=region, category=category, customer_bin=customer_bin,
                 supplier_bin=supplier_bin, min_amount=min_amount, max_amount=max_amount,
                 date_from=date_from, date_to=date_to, limit=limit)
    return [{**c.model_dump(), "risk_flags": risk_flags(c)} for c in get_source().search_contracts(f)]


@app.get("/api/contracts/{contract_id}")
def get_contract(contract_id: int):
    """Contract card: the contract, savings, explained risk flags, its tender and a link to the source."""
    src = get_source()
    c = src.get_contract(contract_id)
    if not c:
        raise HTTPException(404, "Contract not found")
    tender = src.get_tender(c.tender_id) if c.tender_id else None
    details = risk_flag_details(c)
    return {
        **c.model_dump(),
        **contract_savings(c),
        "risk_flags": [f["title"] for f in details],
        "risk_details": details,
        "tender": tender.model_dump(include={"id", "number", "title", "status", "amount", "source_url"})
        if tender else None,
        # The portal page of the announcement the contract came from; None on demo data.
        "source_url": tender.source_url if tender else None,
    }


@app.get("/api/compare")
def compare(ids: str = Query(..., description="Comma-separated contract ids, e.g. 5004,5010")):
    src = get_source()
    items = [src.get_contract(int(i)) for i in ids.split(",") if i.strip().isdigit()]
    return compare_contracts([c for c in items if c])


@app.get("/api/analytics")
def analytics(region: Optional[str] = None, category: Optional[str] = None,
              date_from: Optional[str] = None, date_to: Optional[str] = None):
    f = _filters(region=region, category=category, date_from=date_from, date_to=date_to, limit=10_000)
    src = get_source()
    return {"tenders": tenders_summary(src.search_tenders(f)),
            "contracts": contracts_summary(src.search_contracts(f))}


@app.post("/api/agent/chat")
def agent_chat(req: ChatRequest):
    return chat(req)


@app.get("/")
def index():
    return FileResponse(WEB_DIR / "index.html")


app.mount("/static", StaticFiles(directory=WEB_DIR), name="static")
