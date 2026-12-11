"""Client for the Unified Services (OWS) API of goszakup.gov.kz.

API: https://ows.goszakup.gov.kz/v3/graphql  (header: Authorization: Bearer <token>)
Schema reference: https://ows.goszakup.gov.kz/help

The token is issued by the Finance Ministry / Center of Electronic Finance
on request. GraphQL field names used below follow the v3 schema; if the
operator renames fields, adjust them in `queries.py` and the `_map_*`
functions only — the rest of the app works with the unified models.
"""
from typing import Any, Optional

import httpx

from app.goszakup import queries
from app.goszakup.base import DataSource
from app.models import Contract, SearchFilters, Tender


def _first(d: dict, *keys: str, default: Any = None) -> Any:
    for k in keys:
        v = d.get(k)
        if v not in (None, ""):
            return v
    return default


def _date(v: Optional[str]) -> Optional[str]:
    return v[:10] if v else None


class GoszakupError(RuntimeError):
    pass


class GoszakupSource(DataSource):
    def __init__(self, url: str, token: str, timeout: float = 30.0):
        if not token:
            raise GoszakupError("GOSZAKUP_TOKEN is empty. Set it in .env or use DATA_SOURCE=mock.")
        self.url = url
        self.http = httpx.Client(
            timeout=timeout,
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
        )

    # ---- low level -------------------------------------------------------
    def _gql(self, query: str, variables: dict) -> dict:
        resp = self.http.post(self.url, json={"query": query, "variables": variables})
        resp.raise_for_status()
        payload = resp.json()
        if payload.get("errors"):
            raise GoszakupError(str(payload["errors"]))
        return payload.get("data") or {}

    # ---- mapping ---------------------------------------------------------
    @staticmethod
    def _map_tender(r: dict) -> Tender:
        return Tender(
            id=int(r["id"]),
            number=str(_first(r, "numberAnno", default=r["id"])),
            title=_first(r, "nameRu", "nameKz", default=""),
            method=_first(r, "RefTradeMethods", default={}).get("nameRu") if isinstance(r.get("RefTradeMethods"), dict) else None,
            status=_first(r, "RefBuyStatus", default={}).get("nameRu") if isinstance(r.get("RefBuyStatus"), dict) else None,
            amount=float(_first(r, "totalSum", default=0) or 0),
            customer_name=_first(r, "customerNameRu", "orgNameRu"),
            customer_bin=_first(r, "customerBin", "orgBin"),
            publish_date=_date(_first(r, "publishDate")),
            end_date=_date(_first(r, "endDate")),
            lots_count=_first(r, "countLots"),
            source_url=f"https://goszakup.gov.kz/ru/announce/index/{r['id']}",
        )

    @staticmethod
    def _map_contract(r: dict) -> Contract:
        return Contract(
            id=int(r["id"]),
            number=str(_first(r, "contractNumberSys", "contractNumber", default=r["id"])),
            tender_id=_first(r, "trdBuyId"),
            title=_first(r, "descriptionRu"),
            customer_bin=_first(r, "customerBin"),
            supplier_bin=_first(r, "supplierBiin"),
            amount=float(_first(r, "contractSumWnds", "contractSum", default=0) or 0),
            sign_date=_date(_first(r, "signDate", "crdate")),
            status=_first(r, "RefContractStatus", default={}).get("nameRu") if isinstance(r.get("RefContractStatus"), dict) else None,
        )

    # ---- DataSource ------------------------------------------------------
    def search_tenders(self, f: SearchFilters) -> list[Tender]:
        flt: dict[str, Any] = {}
        if f.query:
            flt["nameRu"] = f.query
        if f.customer_bin:
            flt["orgBin"] = f.customer_bin
        if f.date_from:
            flt["publishDate"] = [f.date_from, f.date_to or "2100-01-01"]
        data = self._gql(queries.SEARCH_TENDERS, {"filter": flt, "limit": min(f.limit, 200)})
        items = [self._map_tender(r) for r in data.get("TrdBuy") or []]
        return _post_filter(items, f)

    def search_contracts(self, f: SearchFilters) -> list[Contract]:
        flt: dict[str, Any] = {}
        if f.customer_bin:
            flt["customerBin"] = f.customer_bin
        if f.supplier_bin:
            flt["supplierBiin"] = f.supplier_bin
        if f.date_from:
            flt["signDate"] = [f.date_from, f.date_to or "2100-01-01"]
        data = self._gql(queries.SEARCH_CONTRACTS, {"filter": flt, "limit": min(f.limit, 200)})
        items = [self._map_contract(r) for r in data.get("Contract") or []]
        return _post_filter(items, f)

    def get_tender(self, tender_id: int) -> Optional[Tender]:
        data = self._gql(queries.SEARCH_TENDERS, {"filter": {"id": tender_id}, "limit": 1})
        rows = data.get("TrdBuy") or []
        return self._map_tender(rows[0]) if rows else None

    def get_contract(self, contract_id: int) -> Optional[Contract]:
        data = self._gql(queries.SEARCH_CONTRACTS, {"filter": {"id": contract_id}, "limit": 1})
        rows = data.get("Contract") or []
        return self._map_contract(rows[0]) if rows else None


def _post_filter(items: list, f: SearchFilters) -> list:
    """Filters the API cannot apply server-side are applied here."""
    out = []
    for it in items:
        if f.min_amount is not None and it.amount < f.min_amount:
            continue
        if f.max_amount is not None and it.amount > f.max_amount:
            continue
        if f.status and (it.status or "").lower().find(f.status.lower()) < 0:
            continue
        out.append(it)
    return out[: f.limit]
