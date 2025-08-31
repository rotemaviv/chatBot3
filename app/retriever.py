import os
from typing import List, Tuple
import math
import time
import os

from dotenv import load_dotenv
from chromadb import Client
from chromadb.config import Settings
from openai import OpenAI
import json

from app.utils import get_logger
from sentence_transformers import CrossEncoder

load_dotenv()
log = get_logger("retriever")

EMBED_MODEL = os.getenv("EMBED_MODEL", "text-embedding-3-large")
BM25_WEIGHT = float(os.getenv("BM25_WEIGHT", "0.35"))
VECTOR_WEIGHT = float(os.getenv("VECTOR_WEIGHT", "0.65"))
TOP_K = int(os.getenv("TOP_K", "6"))
HYBRID_CANDIDATES = int(os.getenv("HYBRID_CANDIDATES", "40"))
RERANK_MODEL = os.getenv("RERANK_MODEL", "cross-encoder/ms-marco-MiniLM-L-6-v2")
CHROMA_PATH = os.getenv("CHROMA_PATH", "/app/data/chroma")
try:
    import rank_bm25  # type: ignore
    from rank_bm25 import BM25Okapi  # type: ignore
    HAS_BM25 = True
except Exception:
    HAS_BM25 = False

_client = OpenAI()
_reranker = None
try:
    _reranker = CrossEncoder(RERANK_MODEL)
except Exception as e:
    log.error(f"Cross-Encoder init failed: {e}")
_col = None
try:
    _db = Client(Settings(persist_directory=CHROMA_PATH, anonymized_telemetry=False))
    _col = _db.get_or_create_collection("pharma_kb")
except Exception as e:
    log.error(f"Chroma init failed: {e}")


def _embed(text: str) -> List[float]:
    """Create an embedding for a single text."""
    resp = _client.embeddings.create(model=EMBED_MODEL, input=[text])
    return resp.data[0].embedding


def retrieve(query: str, k: int = TOP_K) -> List[Tuple[str, dict]]:
    """Hybrid retrieval: vector + optional BM25 re-score; return top-k."""
    q = (query or "").strip()
    if not q:
        return []

    # Optional Redis cache
    cache_key = None
    redis_client = None
    REDIS_URL = os.getenv("REDIS_URL", "")
    if REDIS_URL:
        try:
            import redis as _redis
            redis_client = _redis.Redis.from_url(REDIS_URL, decode_responses=True)
            cache_key = f"rag:retrieve:v1:{q}:{k}"
            cached = redis_client.get(cache_key)
            if cached:
                try:
                    pairs = json.loads(cached)
                    return [(p[0], p[1]) for p in pairs]
                except Exception:
                    pass
        except Exception as e:
            log.error(f"Redis unavailable: {e}")

    # Vector stage: fetch more candidates than needed
    if _col is None:
        return []
    qemb = _embed(q)
    res = _col.query(query_embeddings=[qemb], n_results=max(k, HYBRID_CANDIDATES))
    docs = res.get("documents", [[]])[0]
    metas = res.get("metadatas", [[]])[0]
    vec_pairs = list(zip(docs, metas))

    if not vec_pairs:
        return []

    # Optional BM25 re-weighting over candidates
    if HAS_BM25 and len(vec_pairs) > k:
        corpus = [d or "" for d, _ in vec_pairs]
        tokenized_corpus = [c.split() for c in corpus]
        bm25 = BM25Okapi(tokenized_corpus)
        bm_scores = bm25.get_scores(q.split())
        # Combine scores (normalize bm25 to 0..1)
        max_bm = max(bm_scores) or 1.0
        combined = []
        for i, (doc, meta) in enumerate(vec_pairs):
            bm = (bm_scores[i] / max_bm) if max_bm else 0.0
            # no vector scores exposed here; approximate by rank weight
            vec_rank = i + 1
            vec = 1.0 / vec_rank
            score = VECTOR_WEIGHT * vec + BM25_WEIGHT * bm
            combined.append((score, doc, meta))
        combined.sort(key=lambda x: x[0], reverse=True)
        vec_pairs = [(doc, meta) for _, doc, meta in combined[:min(len(combined), HYBRID_CANDIDATES)]]
    else:
        vec_pairs = vec_pairs[:min(len(vec_pairs), HYBRID_CANDIDATES)]

    # Cross-Encoder re-rank to Top-k
    if _reranker and vec_pairs:
        try:
            pairs = [[q, d or ""] for d, _ in vec_pairs]
            scores = _reranker.predict(pairs)
            reranked = sorted(zip(scores, vec_pairs), key=lambda x: x[0], reverse=True)
            vec_pairs = [vp for _, vp in reranked[:k]]
        except Exception as e:
            log.error(f"Cross-Encoder rerank failed: {e}")

    log.debug(f"retrieve: {len(vec_pairs)} hits for '{q[:48]}…'")

    # Cache store
    if cache_key and redis_client:
        try:
            redis_client.setex(cache_key, int(os.getenv("RAG_CACHE_TTL", "600")), json.dumps(vec_pairs))
        except Exception:
            pass

    return vec_pairs
