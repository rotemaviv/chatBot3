import os
import glob
from typing import List, Dict, Tuple

from dotenv import load_dotenv
from bs4 import BeautifulSoup
from trafilatura import extract
from pypdf import PdfReader
from chromadb import PersistentClient
from openai import OpenAI

from utils import clean_text, chunk, get_logger

load_dotenv()
log = get_logger("ingest")

# --- ENV ---
BASE_URL = os.getenv("BASE_URL", "https://pharma-tamar.com").rstrip("/")
EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
CHROMA_PATH = os.getenv("CHROMA_PATH", "/app/data/chroma")
HTML_DIR = os.path.join("data", "html")
PDF_DIR = os.path.join("data", "pdfs")
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "900"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))

# --- Clients ---
client = OpenAI()
db = PersistentClient(path=CHROMA_PATH)  # persistence אוטומטית; אין persist()
col = db.get_or_create_collection("pharma_kb")


# -----------------------------
# Helpers
# -----------------------------
def parse_html_title(raw_html: str) -> str:
    """ניסיון לחלץ <title> קריא מה-HTML לצורך 'שם מקור' ידידותי."""
    try:
        soup = BeautifulSoup(raw_html, "lxml")
        if soup.title and soup.title.string:
            return clean_text(soup.title.string)
    except Exception:
        pass
    return ""


def load_html(fp: str) -> Tuple[str, str, str, str]:
    """
    קורא קובץ HTML מהדיסק ומחזיר:
      (טקסט נקי, friendly_title, source_url, file_title)
    """
    try:
        raw = open(fp, "r", encoding="utf-8", errors="ignore").read()
    except Exception as e:
        log.warning(f"read html failed {fp}: {e}")
        return "", "", "", ""

    text = extract(raw, include_links=True, include_comments=False) or ""
    if not text:
        soup = BeautifulSoup(raw, "lxml")
        for x in soup.select("script,style,noscript"):
            x.decompose()
        text = soup.get_text(" ")

    text = clean_text(text)
    friendly_title = parse_html_title(raw) or os.path.basename(fp).replace(".html", "")

    # ניסיון לשחזר URL מקור (שם קובץ → path). אם השם הוא "index" וכו' יתכן שזה דף-בית/מסלול שונה.
    base_name = os.path.basename(fp).replace(".html", "")
    source_url = f"{BASE_URL}/{base_name}"

    file_title = os.path.basename(fp)
    return text, friendly_title, source_url, file_title


def load_pdf(fp: str) -> Tuple[str, str]:
    """קורא PDF טקסטואלי (ללא OCR) ומחזיר (טקסט, friendly_title)."""
    try:
        r = PdfReader(fp)
        pages = [clean_text(p.extract_text() or "") for p in r.pages]
        text = "\n".join([p for p in pages if p])
    except Exception as e:
        log.warning(f"read pdf failed {fp}: {e}")
        return "", ""
    friendly_title = os.path.splitext(os.path.basename(fp))[0]
    return text, friendly_title


def embed_texts(texts: List[str]) -> List[List[float]]:
    """יוצר embeddings למספר טקסטים."""
    if not texts:
        return []
    resp = client.embeddings.create(model=EMBED_MODEL, input=texts)
    return [d.embedding for d in resp.data]


# -----------------------------
# Main ingestion
# -----------------------------
def make_doc_records() -> List[Dict]:
    docs: List[Dict] = []

    # HTML pages saved by crawler
    for fp in glob.glob(os.path.join(HTML_DIR, "*.html")):
        txt, friendly_title, src_url, file_title = load_html(fp)
        if not txt:
            continue
        docs.append(
            {
                "id": fp,
                "text": txt,
                "source": src_url,
                "title": file_title,
                "friendly_title": friendly_title,
            }
        )

    # PDFs (leaflets, וכו') אם הוספת לתיקייה
    for fp in glob.glob(os.path.join(PDF_DIR, "*.pdf")):
        txt, friendly_title = load_pdf(fp)
        if not txt:
            continue
        docs.append(
            {
                "id": fp,
                "text": txt,
                "source": fp,  # במקרה PDF נשאיר נתיב קובץ כמקור; אפשר להחליף ל-URL אם יש
                "title": os.path.basename(fp),
                "friendly_title": friendly_title,
            }
        )

    return docs


def index_docs(docs: List[Dict]) -> None:
    total_chunks = 0
    for d in docs:
        pieces = chunk(d["text"], size=CHUNK_SIZE, overlap=CHUNK_OVERLAP)
        if not pieces:
            continue

        embs = embed_texts(pieces)
        ids = [f"{d['id']}#{i}" for i in range(len(pieces))]
        metas = [
            {
                "source": d["source"],
                "title": d["title"],
                "friendly_title": d.get("friendly_title", ""),
                "chunk": i,
            }
            for i in range(len(pieces))
        ]

        col.add(ids=ids, documents=pieces, embeddings=embs, metadatas=metas)
        total_chunks += len(pieces)
        log.info(f"Indexed {len(pieces)} chunks from {d['friendly_title'] or d['title']}")

    log.info(f"Done. Total chunks: {total_chunks}")


if __name__ == "__main__":
    os.makedirs(HTML_DIR, exist_ok=True)
    os.makedirs(PDF_DIR, exist_ok=True)
    documents = make_doc_records()
    log.info(f"Found {len(documents)} documents")
    index_docs(documents)
