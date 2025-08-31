import os
import re
import time
import asyncio
from urllib.parse import urljoin, urlparse
from typing import Set, Deque
from collections import deque

import httpx
from bs4 import BeautifulSoup
from dotenv import load_dotenv

from app.utils import is_same_site, request_headers, clean_text, get_logger

load_dotenv()
log = get_logger("crawler")

BASE_URL = os.getenv("BASE_URL", "https://pharma-tamar.com").rstrip("/")
CRAWL_MAX_PAGES = int(os.getenv("CRAWL_MAX_PAGES", "2000"))
OUT_DIR = os.path.join("data", "html")
FETCH_TIMEOUT = float(os.getenv("CRAWL_TIMEOUT", "30"))
PAUSE_SECONDS = float(os.getenv("CRAWL_PAUSE", "0.15"))

# Restrict to relevant sections to keep the corpus clean
ALLOW_SUBSTR = (
    "/product/", "/category/", "/%D7%97%D7%A0%D7%95%D7%AA/", "/plants/", "/about", "/blog", "/en/about"
)

os.makedirs(OUT_DIR, exist_ok=True)


def _safe_name(url: str) -> str:
    # Stable filename derived from URL path
    path = urlparse(url).path or "index"
    name = re.sub(r"[^a-zA-Z0-9_-]+", "_", path.strip("/")) or "index"
    return (name[:160] or "page") + ".html"


async def fetch(client: httpx.AsyncClient, url: str) -> str:
    try:
        r = await client.get(url, timeout=FETCH_TIMEOUT)
        if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
            return r.text
    except Exception as e:
        log.warning(f"fetch failed {url}: {e}")
    return ""


def should_visit(u: str) -> bool:
    if not is_same_site(u, BASE_URL):
        return False
    return any(s in u for s in ALLOW_SUBSTR)


def discover_links(base_url: str, html: str) -> list[str]:
    out = []
    soup = BeautifulSoup(html, "lxml")
    for a in soup.select("a[href]"):
        href = a.get("href", "").strip()
        if not href:
            continue
        u = urljoin(base_url, href)
        if should_visit(u):
            out.append(u)
    return out


async def crawl() -> None:
    headers = request_headers()
    q: Deque[str] = deque([BASE_URL + "/"])  # seed with homepage
    seen: Set[str] = set()

    async with httpx.AsyncClient(headers=headers, follow_redirects=True) as client:
        while q and len(seen) < CRAWL_MAX_PAGES:
            url = q.popleft()
            if url in seen:
                continue
            seen.add(url)

            html = await fetch(client, url)
            if not html:
                continue

            # save file
            fp = os.path.join(OUT_DIR, _safe_name(url))
            with open(fp, "w", encoding="utf-8", errors="ignore") as f:
                f.write(html)

            # enqueue new links
            for u in discover_links(url, html):
                if u not in seen:
                    q.append(u)

            time.sleep(PAUSE_SECONDS)

    log.info(f"Crawled {len(seen)} pages → {OUT_DIR}")


if __name__ == "__main__":
    asyncio.run(crawl())
