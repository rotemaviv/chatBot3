from pydantic import BaseModel, Field
from typing import List
from typing import Optional

class ChatRequest(BaseModel):
    message: str = Field(..., description="User's query in Hebrew or English")
    history: List[str] = Field(default_factory=list, description="Optional short chat history context")

class ChatResponse(BaseModel):
    answer: str
    sources: list
    handoff_recommended: bool = False


class ShippingQueryRequest(BaseModel):
    order_id: str
    phone: Optional[str] = None
    email: Optional[str] = None

class ShippingItemOut(BaseModel):
    sku: str
    name: str
    qty: int

class ShippingQueryResponse(BaseModel):
    found: bool
    order_id: Optional[str] = None
    status: Optional[str] = None
    carrier: Optional[str] = None
    tracking_number: Optional[str] = None
    eta: Optional[str] = None
    last_update: Optional[str] = None
    items: list[ShippingItemOut] = []
    message: Optional[str] = None
