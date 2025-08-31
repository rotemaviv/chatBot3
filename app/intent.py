# app/intent.py
import re
from typing import Literal, Optional

SMALLTALK = re.compile(
    r"^(היי|הי|שלום( רב)?|מה נשמע|מה שלומ(ך|ך\?)|בוקר טוב|צהריים טובים|ערב טוב|הכל טוב\??|מה קורה)\W*$",
    re.I,
)

SENSITIVE_HINTS = [
    "מינון", "מינונים", "כמה לקחת", "כמה טיפות", "כמה כמוסות",
    "אינטראקצ", "יחד עם", "תרופה אחרת", "תופעות לוואי",
    "הריון", "בהריון", "הנקה", "מניקה", "ילד", "ילדים", "תינוק",
    "לחץ דם", "סוכר", "סכרת", "כבד", "כליות", "מחלת רקע", "מרשם",
]

PRODUCT_HINTS = ["מוצר", "עלון", "תכשיר", "SKU", "קטלוג", "Product", "Leaflet"]

def classify_intent(text: str) -> Literal["smalltalk","product_info","order_status","sensitive","agent_request","general"]:
    t = (text or "").strip()
    if SMALLTALK.match(t):
        return "smalltalk"
    if any(k in t for k in ["עלון", "תכשיר", "תערובת", "מוצר", "שמן", "צמח", "SKU", "קטלוג", "Leaflet", "Product"]):
        return "product_info"
    if any(k in t for k in SENSITIVE_HINTS):
        return "sensitive"
    if any(k in t for k in ["סטטוס הזמנה", "מספר הזמנה", "משלוח", "הזמנה"]):
        return "order_status"
    if any(k in t for k in ["נציג", "אדם", "חבר צוות", "תמיכה טכנית"]):
        return "agent_request"
    return "general"


# Heuristic extraction of product name or SKU from a free-text message
SKU_RE = re.compile(r"\bSKU[:\s\-]*([A-Za-z0-9\-_.]{3,})\b", re.I)
QUOTED_RE = re.compile(r"[\"'״”’]([^\"'”’]{2,})[\"'”’]")

def extract_product(text: str) -> Optional[str]:
    if not text:
        return None
    m = SKU_RE.search(text)
    if m:
        return m.group(1)
    # common patterns: מוצר X, עלון Y
    m = re.search(r"(?:מוצר|עלון|תכשיר)[:\s\-]+([^,.\n]{2,40})", text)
    if m:
        return m.group(1).strip()
    m = QUOTED_RE.search(text)
    if m:
        return m.group(1).strip()
    return None
