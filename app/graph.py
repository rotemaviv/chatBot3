# app/graph.py
import os
import re
from typing import List, Dict, Optional, Literal, Any, Tuple

from pydantic import BaseModel, Field
from langgraph.graph import StateGraph, START, END

from app.intent import classify_intent, extract_product
from app.retriever import retrieve
from app.generation import answer_with_context
from app.shipping_service import find_order

# פרטי יצירת קשר לנציג (מועברים גם דרך /api/config)
AGENT_WHATSAPP = os.getenv("AGENT_WHATSAPP", "").strip()
AGENT_EMAIL = os.getenv("AGENT_EMAIL", "").strip()

# -----------------------------
#           STATE
# -----------------------------
class Ctx(BaseModel):
    message: str
    intent: Literal["smalltalk","product_info","order_status","sensitive","agent_request","general","unknown"] = "unknown"
    retrieved: List[Dict[str, Any]] = Field(default_factory=list)
    sources: List[Any] = Field(default_factory=list)
    answer: str = ""
    handoff: bool = False
    # תוצאת הזמנה (אם זוהי שאילתת סטטוס)
    order: Optional[Dict[str, Any]] = None
    # זיכרון קצר: מוצר אחרון, הזמנה אחרונה
    last_product: Optional[str] = None
    last_order_id: Optional[str] = None
    history: List[str] = Field(default_factory=list)

# -----------------------------
#     HELPERS: order parser
# -----------------------------
PHONE_RE = re.compile(r"(?:\+?972[-\s]?)?0?5\d[-\s]?\d{3}[-\s]?\d{4}")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
ORDER_RE = re.compile(r"\b(\d{6,})\b")

def extract_order_fields(text: str) -> Dict[str, Optional[str]]:
    msg = text or ""
    phone = None
    email = None
    order_id = None

    m = PHONE_RE.search(msg)
    if m:
        phone = re.sub(r"\D", "", m.group(0))  # ספרות בלבד

    m = EMAIL_RE.search(msg)
    if m:
        email = m.group(0)

    m = ORDER_RE.search(msg)
    if m:
        order_id = m.group(1)

    return {"order_id": order_id, "phone": phone, "email": email}

# -----------------------------
#            NODES
# -----------------------------
def node_classify(state: Ctx) -> Ctx:
    return state.copy(update={"intent": classify_intent(state.message)})

def node_guardrails(state: Ctx) -> Ctx:
    if state.intent in {"sensitive", "agent_request"}:
        return state.copy(update={"handoff": True})
    return state

def node_smalltalk(state: Ctx) -> Ctx:
    return state.copy(update={"answer": "היי! 😊 איך אפשר לעזור לך היום?"})

def node_order_status(state: Ctx) -> Ctx:
    fields = extract_order_fields(state.message)
    order_id, phone, email = fields["order_id"], fields["phone"], fields["email"]

    if not order_id:
        msg = (
            "בשמחה אבדוק את סטטוס ההזמנה. כדי שאאתר אותה, אפשר לשלוח **מספר הזמנה** "
            "(ואם יש—גם טלפון/אימייל שהוזנו בהזמנה).\n"
            "לדוגמה: `12345678 050-1234567 user@example.com`"
        )
        return state.copy(update={"answer": msg})

    rec = find_order(order_id=order_id, phone=phone, email=email)
    if not rec:
        return state.copy(update={"answer": "לא נמצאה הזמנה תואמת. בדקו את המספר והפרטים ונסו שוב."})

    items_str = " • " + "\n • ".join([f"{i.qty}× {i.name} (SKU {i.sku})" for i in rec.items]) if rec.items else ""
    answer = (
        f"סטטוס הזמנה **{rec.order_id}**: {rec.status or 'לא זמין'}\n"
        f"מוביל: {rec.carrier or '-'} | מס׳ מעקב: {rec.tracking_number or '-'}\n"
        f"ETA: {rec.eta or '-'} | עודכן לאחרונה: {rec.last_update or '-'}\n"
        f"פריטים:{items_str if items_str else ' -'}"
    )
    return state.copy(update={"answer": answer, "order": {
        "order_id": rec.order_id,
        "status": rec.status,
        "carrier": rec.carrier,
        "tracking_number": rec.tracking_number,
        "eta": rec.eta,
        "last_update": rec.last_update,
        "items": [{"sku": i.sku, "name": i.name, "qty": i.qty} for i in rec.items],
    }, "last_order_id": rec.order_id})

def node_product_rag(state: Ctx) -> Ctx:
    prod = extract_product(state.message) or state.last_product
    q = state.message if not prod else f"{state.message}\n(מוצר נוכחי: {prod})"
    ctx_items = retrieve(q)
    if not ctx_items:
        return state.copy(update={
            "answer": "לא מצאתי מקור באתר לשאלה הזו. נסו לנסח עם שם מוצר/קטגוריה מדויקים.",
            "sources": [],
            "retrieved": [],
            "last_product": prod,
        })
    answer, sources, used_ctx = answer_with_context(q, ctx_items, intent="product_info", history=state.history)
    return state.copy(update={"answer": answer, "sources": sources, "retrieved": used_ctx or [], "last_product": prod})

def node_general_rag(state: Ctx) -> Ctx:
    ctx_items = retrieve(state.message)
    if not ctx_items:
        return state.copy(update={
            "answer": "לא נמצאו קטעי ידע רלוונטיים מהאתר. לא ניתן לענות ללא מקור תואם.",
            "sources": [],
            "retrieved": [],
        })
    answer, sources, used_ctx = answer_with_context(state.message, ctx_items, intent="general", history=state.history)
    return state.copy(update={"answer": answer, "sources": sources, "retrieved": used_ctx or []})

def node_handoff(state: Ctx) -> Ctx:
    extras = []
    if AGENT_WHATSAPP:
        extras.append(f"וואטסאפ: {AGENT_WHATSAPP}")
    if AGENT_EMAIL:
        extras.append(f"אימייל: {AGENT_EMAIL}")
    contact = " | ".join(extras) if extras else "נשמח לחזור אליך—השאר פרטים."
    answer = (
        "זו שאלה רפואית/רגישה ולכן נעדיף לחבר לנציג מוסמך 🙏\n"
        f"{contact}"
    )
    return state.copy(update={"answer": answer, "handoff": True})

def node_fallback(state: Ctx) -> Ctx:
    return state.copy(update={"answer":
        "לא לגמרי הבנתי—אפשר לנסח מחדש או לבחור קטגוריה: מידע על מוצר, סטטוס הזמנה, או שיחה עם נציג?"
    })

# -----------------------------
#           GRAPH
# -----------------------------
graph = StateGraph(Ctx)
graph.add_node("classify", node_classify)
graph.add_node("guardrails", node_guardrails)
graph.add_node("smalltalk", node_smalltalk)
graph.add_node("order_status", node_order_status)
graph.add_node("product_rag", node_product_rag)
graph.add_node("general_rag", node_general_rag)
graph.add_node("handoff", node_handoff)
graph.add_node("fallback", node_fallback)

graph.add_edge(START, "classify")
graph.add_edge("classify", "guardrails")

def router(state: Ctx) -> str:
    if state.handoff:
        return "handoff"
    if state.intent == "smalltalk":
        return "smalltalk"
    if state.intent == "order_status":
        return "order_status"
    if state.intent == "product_info":
        return "product_rag"
    if state.intent == "general":
        return "general_rag"
    return "fallback"

graph.add_conditional_edges(
    "guardrails",
    router,
    ["handoff","smalltalk","order_status","product_rag","general_rag","fallback"]
)

graph.add_edge("handoff", END)
graph.add_edge("smalltalk", END)
graph.add_edge("order_status", END)
graph.add_edge("product_rag", END)
graph.add_edge("general_rag", END)
graph.add_edge("fallback", END)

# קומפילציה אחת ל-App
app_graph = graph.compile()

# פונקציית עטיפה נוחה ל-API
def run_chat(message: str, history: Optional[List[str]] = None) -> Tuple[str, List[Dict[str, Any]], bool]:
    """
    מחזיר (answer, sources, handoff)
    """
    state = Ctx(message=message, history=history or [])
    out = app_graph.invoke(state)
    # out may be a dict-like state; normalize access
    if isinstance(out, dict):
        answer = out.get("answer", "")
        sources = out.get("sources", [])
        handoff = out.get("handoff", False)
    else:
        answer = getattr(out, "answer", "")
        sources = getattr(out, "sources", [])
        handoff = getattr(out, "handoff", False)
    # history is used earlier in generation; returned via answer/sources now
    return answer, sources, handoff
