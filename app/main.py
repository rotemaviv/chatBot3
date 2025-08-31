import dotenv
import os
import re
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Depends, HTTPException, Header, Request
from starlette.responses import JSONResponse
from starlette import status
import time
import json
import uuid
from functools import lru_cache
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.schemas import ShippingQueryRequest, ShippingQueryResponse, ShippingItemOut, ChatRequest, ChatResponse
from app.shipping_service import find_order
from app.utils import get_logger, cors_origins_from_env
from app.graph import run_chat
from app.retriever import _embed as _test_embed
# ---------- Intent classification ----------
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

def classify_intent(text: str) -> str:
    t = text.strip()
    if SMALLTALK.match(t):
        return "smalltalk"
    if any(k in t for k in ["עלון", "תכשיר", "תערובת", "מוצר", "שמן", "צמח"]):
        return "product_info"
    if any(k in t for k in SENSITIVE_HINTS):
        return "sensitive"
    if any(k in t for k in ["סטטוס הזמנה", "מספר הזמנה", "משלוח", "הזמנה"]):
        return "order_status"
    if any(k in t for k in ["נציג", "אדם", "חבר צוות", "תמיכה טכנית"]):
        return "agent_request"
    return "general"


# ---------- Setup ----------
load_dotenv()
log = get_logger("api")

# ENV
HOST = os.getenv("HOST", "0.0.0.0")  # uvicorn will read this via docker command
PORT = int(os.getenv("PORT", "8000"))
CORS_ORIGINS = cors_origins_from_env(os.getenv("CORS_ORIGINS", "*"))
API_BEARER_TOKEN = os.getenv("API_BEARER_TOKEN", "").strip()
AGENT_WHATSAPP = os.getenv("AGENT_WHATSAPP", "").strip()
AGENT_EMAIL = os.getenv("AGENT_EMAIL", "").strip()
AI_DISABLE_LOCK = os.getenv("AI_DISABLE_LOCK", "/app/data/.ai_disabled")

# If you use wildcard origins, you can't send credentials per CORS spec.
ALLOW_CREDENTIALS = False if ("*" in CORS_ORIGINS or CORS_ORIGINS == ["*"]) else True


# ---------- Security ----------
async def require_bearer(authorization: Optional[str] = Header(None)):
    """Optional Bearer token protection for /api/chat."""
    if not API_BEARER_TOKEN:
        return  # auth disabled
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    if token != API_BEARER_TOKEN:
        raise HTTPException(status_code=403, detail="Invalid token")


# ---------- API sub-app (mounted at /api) ----------
api = FastAPI(title="Pharma-Tamar Chatbot API", version="1.0.0")

api.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=ALLOW_CREDENTIALS,
    allow_methods=["*"],
    allow_headers=["*"],
)

@api.get("/")
async def api_root():
    return {"ok": True, "service": "pharma-tamar-chatbot", "version": api.version}

@api.get("/health")
async def health():
    return {"status": "healthy"}

# Prometheus metrics
REQ_COUNTER = Counter("http_requests_total", "Total HTTP requests", ["method","path","status"])
REQ_LATENCY = Histogram("http_request_duration_seconds", "Request latency", ["path"])
ERROR_COUNTER = Counter("http_errors_total", "Total HTTP errors", ["path","code"])

@api.get("/metrics")
async def metrics():
    return JSONResponse(content=generate_latest().decode("utf-8"), media_type=CONTENT_TYPE_LATEST)

@api.get("/config")
async def cfg():
    return {
        "whatsapp": AGENT_WHATSAPP,
        "email": AGENT_EMAIL,
        "ai_enabled": not os.path.exists(AI_DISABLE_LOCK),
        "auth_required": bool(API_BEARER_TOKEN),
    }

@api.get("/debug/openai")
async def debug_openai():
    info: dict = {"ok": True}
    try:
        # tiny embed test
        vec = _test_embed("hello")
        info["embed_len"] = len(vec or [])
    except Exception as e:
        info["ok"] = False
        info["embed_error"] = str(e)
    try:
        # tiny chat test via graph path to exercise client
        ans, srcs, hd = run_chat("שלום", history=[])
        info["chat_sample"] = bool(ans)
    except Exception as e:
        info["ok"] = False
        info["chat_error"] = str(e)
    return info

@api.post("/chat", response_model=ChatResponse, dependencies=[Depends(require_bearer)])
async def chat(req: ChatRequest):
    msg = (req.message or "").strip()
    if not msg:
        raise HTTPException(status_code=422, detail="Empty message")

    # AI disable switch via lock file
    if os.path.exists(AI_DISABLE_LOCK):
        fallback = ("מצב AI כבוי זמנית. ניתן לפנות לנציג או לנסות שוב מאוחר יותר.")
        return ChatResponse(answer=fallback, sources=[], handoff_recommended=True)

    # Simple in-process cache by normalized message (use Redis in prod)
    key = msg.lower()
    cached = _chat_cache_get(key)
    if cached is not None:
        return ChatResponse(**cached)

    try:
        answer, sources, handoff = run_chat(msg, history=req.history or [])
        out = ChatResponse(answer=answer, sources=sources, handoff_recommended=handoff)
    except Exception as e:
        log.error(f"/api/chat failed: {e}")
        # expose minimal error to client for debugging
        raise HTTPException(status_code=500, detail=f"שגיאת AI: {str(e)}")
    _chat_cache_put(key, out.model_dump())
    return out


@api.post("/shipping/query", response_model=ShippingQueryResponse)
async def shipping_query(req: ShippingQueryRequest):
    rec = find_order(order_id=req.order_id, phone=req.phone, email=req.email)
    if not rec:
        return ShippingQueryResponse(found=False, message="לא נמצאה הזמנה תואמת. בדקו את המספר והפרטים.")
    return ShippingQueryResponse(
        found=True,
        order_id=rec.order_id,
        status=rec.status,
        carrier=rec.carrier,
        tracking_number=rec.tracking_number,
        eta=rec.eta,
        last_update=rec.last_update,
        items=[ShippingItemOut(sku=i.sku, name=i.name, qty=i.qty) for i in rec.items],
        message=None,
    )


# ---------- Root app (serves the frontend) ----------
app = FastAPI(title="Pharma-Tamar Chatbot", version="1.0.0")


# --- Root health & ready (כדי למנוע 404 בלוגים) ---
@app.get("/health", tags=["infra"])
async def root_health():
    # קל ומהיר: רק מדד קיום השרת
    return {"status": "healthy", "service": "pharma-tamar", "scope": "root"}

@app.get("/ready", tags=["infra"])
async def root_ready():
    # כאן אפשר להוסיף בדיקות מוכנות אמיתיות (DB / וקטור-סטור / קבצים)
    try:
        # example: ping קצר לרכיב ליבה אם תרצה
        # retriever.ping() או כל בדיקה קלה אחרת
        return {"ready": True}
    except Exception as e:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"ready": False, "error": str(e)},
        )
# --- Correlation-Id & structured logging middleware ---
@app.middleware("http")
async def add_correlation_and_logging(request: Request, call_next):
    start = time.perf_counter()
    corr_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
    request.state.correlation_id = corr_id
    # Log request start
    try:
        log.info(json.dumps({
            "event": "request",
            "correlation_id": corr_id,
            "method": request.method,
            "path": request.url.path,
            "query": str(request.url.query),
            "client": request.client.host if request.client else None,
            "ua": request.headers.get("user-agent")
        }, ensure_ascii=False))
    except Exception:
        pass
    path = request.url.path
    # Metrics timer
    with REQ_LATENCY.labels(path=path).time():
        response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    response.headers["X-Request-ID"] = corr_id
    try:
        log.info(json.dumps({
            "event": "response",
            "correlation_id": corr_id,
            "method": request.method,
            "path": request.url.path,
            "status": response.status_code,
            "duration_ms": duration_ms
        }, ensure_ascii=False))
    except Exception:
        pass
    try:
        REQ_COUNTER.labels(method=request.method, path=path, status=str(response.status_code)).inc()
        if response.status_code >= 400:
            ERROR_COUNTER.labels(path=path, code=str(response.status_code)).inc()
    except Exception:
        pass
    return response
# Mount the API at /api
app.mount("/api", api)

# -----------------
# Tiny in-memory cache (LRU + TTL)
# -----------------
_CACHE: dict[str, tuple[float, dict]] = {}
_CACHE_TTL = float(os.getenv("API_CACHE_TTL_SECONDS", "60"))
_CACHE_MAX = int(os.getenv("API_CACHE_MAX", "512"))

def _chat_cache_get(key: str):
    rec = _CACHE.get(key)
    if not rec:
        return None
    ts, val = rec
    if (time.time() - ts) > _CACHE_TTL:
        try: del _CACHE[key]
        except Exception: pass
        return None
    return val

def _chat_cache_put(key: str, val: dict):
    try:
        if len(_CACHE) >= _CACHE_MAX:
            # drop oldest
            oldest = min(_CACHE.items(), key=lambda kv: kv[1][0])[0]
            _CACHE.pop(oldest, None)
        _CACHE[key] = (time.time(), val)
    except Exception:
        pass

# --------------
# Admin: enable/disable AI via lock file (protected by bearer if configured)
# --------------
@api.post("/admin/ai/disable", dependencies=[Depends(require_bearer)])
async def admin_ai_disable():
    try:
        os.makedirs(os.path.dirname(AI_DISABLE_LOCK), exist_ok=True)
        with open(AI_DISABLE_LOCK, "w", encoding="utf-8") as f:
            f.write("disabled\n")
        return {"ok": True, "ai_enabled": False}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@api.post("/admin/ai/enable", dependencies=[Depends(require_bearer)])
async def admin_ai_enable():
    try:
        if os.path.exists(AI_DISABLE_LOCK):
            os.remove(AI_DISABLE_LOCK)
        return {"ok": True, "ai_enabled": True}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# Serve the web client (everything under /) with SPA fallback
# - html=True makes "/" serve public/index.html automatically
# - also serves /favicon.ico if you put it in public/
app.mount("/", StaticFiles(directory="public", html=True), name="public")

# Note: run via docker:
# uvicorn app.main:app --host 0.0.0.0 --port 8000
