from abc import ABC, abstractmethod
from typing import Optional

from app.models import Contract, SearchFilters, Tender


class DataSource(ABC):
    """Common interface for any procurement data provider."""

    @abstractmethod
    def search_tenders(self, f: SearchFilters) -> list[Tender]: ...

    @abstractmethod
    def search_contracts(self, f: SearchFilters) -> list[Contract]: ...

    @abstractmethod
    def get_tender(self, tender_id: int) -> Optional[Tender]: ...

    @abstractmethod
    def get_contract(self, contract_id: int) -> Optional[Contract]: ...
