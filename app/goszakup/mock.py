import json
from pathlib import Path
from typing import Optional

from app.goszakup.base import DataSource
from app.models import Contract, SearchFilters, Tender

DATA_FILE = Path(__file__).resolve().parents[2] / "data" / "sample_data.json"


def _matches(item: dict, f: SearchFilters, text_fields: tuple[str, ...], date_field: str) -> bool:
    if f.query:
        hay = " ".join(str(item.get(k) or "") for k in text_fields).lower()
        if not all(word in hay for word in f.query.lower().split()):
            return False
    for field in ("region", "category", "status", "method", "customer_bin", "supplier_bin"):
        want = getattr(f, field)
        if want and field in item and want.lower() not in str(item.get(field) or "").lower():
            return False
        if want and field not in item:
            return False
    amount = item.get("amount") or 0
    if f.min_amount is not None and amount < f.min_amount:
        return False
    if f.max_amount is not None and amount > f.max_amount:
        return False
    d = item.get(date_field) or ""
    if f.date_from and d < f.date_from:
        return False
    if f.date_to and d > f.date_to:
        return False
    return True


class MockSource(DataSource):
    """Offline demo source backed by data/sample_data.json (fictional data)."""

    def __init__(self, path: Path = DATA_FILE):
        raw = json.loads(path.read_text(encoding="utf-8"))
        self.tenders = raw["tenders"]
        self.contracts = raw["contracts"]

    def search_tenders(self, f: SearchFilters) -> list[Tender]:
        rows = [t for t in self.tenders
                if _matches(t, f, ("title", "subject", "customer_name", "number"), "publish_date")]
        rows.sort(key=lambda t: t["publish_date"], reverse=True)
        return [Tender(**t) for t in rows[: f.limit]]

    def search_contracts(self, f: SearchFilters) -> list[Contract]:
        rows = [c for c in self.contracts
                if _matches(c, f, ("title", "customer_name", "supplier_name", "number"), "sign_date")]
        rows.sort(key=lambda c: c["sign_date"], reverse=True)
        return [Contract(**c) for c in rows[: f.limit]]

    def get_tender(self, tender_id: int) -> Optional[Tender]:
        return next((Tender(**t) for t in self.tenders if t["id"] == tender_id), None)

    def get_contract(self, contract_id: int) -> Optional[Contract]:
        return next((Contract(**c) for c in self.contracts if c["id"] == contract_id), None)
