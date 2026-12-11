from typing import Optional

from pydantic import BaseModel


class Tender(BaseModel):
    id: int
    number: str
    title: str
    category: Optional[str] = None
    subject: Optional[str] = None
    method: Optional[str] = None
    status: Optional[str] = None
    amount: float = 0
    currency: str = "KZT"
    region: Optional[str] = None
    customer_name: Optional[str] = None
    customer_bin: Optional[str] = None
    publish_date: Optional[str] = None
    end_date: Optional[str] = None
    lots_count: Optional[int] = None
    source_url: Optional[str] = None


class Contract(BaseModel):
    id: int
    number: str
    tender_id: Optional[int] = None
    title: Optional[str] = None
    category: Optional[str] = None
    customer_name: Optional[str] = None
    customer_bin: Optional[str] = None
    supplier_name: Optional[str] = None
    supplier_bin: Optional[str] = None
    planned_amount: Optional[float] = None
    amount: float = 0
    currency: str = "KZT"
    region: Optional[str] = None
    method: Optional[str] = None
    sign_date: Optional[str] = None
    status: Optional[str] = None


class SearchFilters(BaseModel):
    query: Optional[str] = None
    region: Optional[str] = None
    category: Optional[str] = None
    status: Optional[str] = None
    method: Optional[str] = None
    customer_bin: Optional[str] = None
    supplier_bin: Optional[str] = None
    min_amount: Optional[float] = None
    max_amount: Optional[float] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    limit: int = 20


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    message: str
    history: list[ChatMessage] = []
