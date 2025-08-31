import csv
import os
from typing import Optional, List, Dict
from app.plugins.shipping.base import ShippingProvider, ShippingRecord, ShippingItem

class CsvShippingProvider(ShippingProvider):
    def __init__(self, csv_path: str):
        self.path = csv_path

    def _load_rows(self) -> List[Dict[str, str]]:
        if not os.path.exists(self.path):
            return []
        with open(self.path, "r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            return [dict(r) for r in reader]

    def get_order(self, order_id: str, phone: Optional[str]=None, email: Optional[str]=None) -> Optional[ShippingRecord]:
        rows = self._load_rows()
        # normalize keys once
        for r in rows:
            r2 = { (k or "").strip().lower(): (v or "").strip() for k,v in r.items() }
            r.clear(); r.update(r2)

        cand = [r for r in rows if r.get("order_id") == order_id]
        if phone:
            cand = [r for r in cand if r.get("phone") and phone in r.get("phone")]
        if email:
            cand = [r for r in cand if r.get("email") and email.lower() == r.get("email").lower()]

        if not cand:
            return None
        r = cand[0]

        # items: expect a JSON-ish mini format OR flat columns; support both
        items: List[ShippingItem] = []
        if r.get("items_json"):
            try:
                import json
                for it in json.loads(r["items_json"]):
                    items.append(ShippingItem(sku=str(it.get("sku","")), name=str(it.get("name","")), qty=int(it.get("qty",1))))
            except Exception:
                pass
        else:
            # fallback: single item columns
            items.append(ShippingItem(sku=r.get("sku",""), name=r.get("item_name",""), qty=int(r.get("qty","1") or "1")))

        extra = {
            "warehouse": r.get("warehouse",""),
            "notes": r.get("notes",""),
        }

        return ShippingRecord(
            order_id=r.get("order_id",""),
            customer_name=r.get("customer_name",""),
            phone=r.get("phone",""),
            email=r.get("email",""),
            status=r.get("status",""),
            carrier=r.get("carrier",""),
            tracking_number=r.get("tracking_number",""),
            eta=r.get("eta",""),
            last_update=r.get("last_update",""),
            items=items,
            extra=extra
        )
