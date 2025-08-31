import os
from typing import Optional
from app.utils import get_logger
from app.plugins.shipping.base import ShippingProvider, ShippingRecord
from app.plugins.shipping.csv_provider import CsvShippingProvider

log = get_logger("shipping")

def make_provider() -> ShippingProvider:
    kind = (os.getenv("SHIPPING_PROVIDER") or "csv").strip().lower()
    if kind == "csv":
        path = os.getenv("SHIPPING_CSV_PATH", "/app/data/shipping/orders.csv")
        log.info(f"Shipping provider: CSV ({path})")
        return CsvShippingProvider(csv_path=path)
    # future: elif kind == "http": return HttpShippingProvider(...)
    # future: elif kind == "db": return DbShippingProvider(...)
    raise ValueError(f"Unsupported SHIPPING_PROVIDER={kind}")

_provider = None

def provider() -> ShippingProvider:
    global _provider
    if _provider is None:
        _provider = make_provider()
    return _provider

def find_order(order_id: str, phone: Optional[str]=None, email: Optional[str]=None) -> Optional[ShippingRecord]:
    return provider().get_order(order_id=order_id, phone=phone, email=email)
