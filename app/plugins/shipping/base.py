from __future__ import annotations
from dataclasses import dataclass
from typing import Optional, List, Dict, Protocol

@dataclass
class ShippingItem:
    sku: str
    name: str
    qty: int

@dataclass
class ShippingRecord:
    order_id: str
    customer_name: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    status: str               # e.g. "paid", "packed", "shipped", "delivered"
    carrier: Optional[str]    # e.g. "DHL"
    tracking_number: Optional[str]
    eta: Optional[str]        # ISO date or human text
    last_update: Optional[str]
    items: List[ShippingItem]
    extra: Dict[str, str]     # any provider-specific fields

class ShippingProvider(Protocol):
    def get_order(self, order_id: str, phone: Optional[str]=None, email: Optional[str]=None) -> Optional[ShippingRecord]:
        ...
