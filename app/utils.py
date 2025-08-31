import os
import re
import logging
from typing import Iterable, List
from urllib.parse import urlparse

# -----------------------------
# Logging
# -----------------------------

def get_logger(name: str = "pharma_tamar") -> logging.Logger:
    logger = logging.getLogger(name)
    if not logger.handlers:
        level = os.getenv("LOG_LEVEL", "info").upper()
        logger.setLevel(getattr(logging, level, logging.INFO))
        h = logging.StreamHandler()
        fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
        h.setFormatter(fmt)
        logger.addHandler(h)
    return logger

log = get_logger()

# -----------------------------
# Text utilities
# -----------------------------

def clean_text(t: str) -> str:
    """Collapse whitespace and strip."""
    if not t:
        return ""
    t = re.sub(r"\s+", " ", t)
    return t.strip()


def chunk(text: str, size: int = 900, overlap: int = 150) -> List[str]:
    """Split text to overlapping windows for retrieval indexing."""
    out: List[str] = []
    i, n = 0, len(text or "")
    step = max(1, size - overlap)
    while i < n:
        part = text[i : i + size]
        if part.strip():
            out.append(part)
        i += step
    return out

# -----------------------------
# URL / site helpers
# -----------------------------

def is_same_site(url: str, base_url: str) -> bool:
    try:
        u, b = urlparse(url), urlparse(base_url)
        if not b.netloc:
            return False
        return (u.netloc or b.netloc) == b.netloc
    except Exception:
        return False


def request_headers() -> dict:
    ua = os.getenv("CRAWL_USER_AGENT", "PharmaTamarBot/1.0 (+http://localhost)")
    return {"User-Agent": ua}

# -----------------------------
# Config helpers
# -----------------------------

def cors_origins_from_env(val: str | None) -> List[str]:
    if not val or val == "*":
        return ["*"]
    return [x.strip() for x in val.split(",") if x.strip()]


def parse_bool(val: str | None, default: bool = False) -> bool:
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "on"}


# -----------------------------
# Medical guardrail (Hebrew)
# -----------------------------
HEALTH_GUARDRAIL = (
    "אתה בוט מידע לאתר פארמה תמר. המידע המובא אינו תחליף לייעוץ רפואי. "
    "בכל שאלה הנוגעת למינונים, אבחנה, הריון/הנקה, מחלות רקע או אינטראקציות — "
    "הדגש את מגבלות המידע והפנה לרופא/רוקח. ענה בעברית פשוטה ותמיד הוסף 'מקורות'."
)
