# Architecture — High-Fidelity RAG with API LLM

**Goal:** accurate, grounded answers using a local retrieval stack (embeddings + vector DB + optional reranker) and a frontier LLM via API for generation. When evidence is missing, the system must say so.

## 1) System Overview

**Request flow**
1. `/answer` (FastAPI) receives a question.
2. **Retriever** embeds the query and fetches **top_k** chunks from the vector DB.
3. **(Optional) Reranker** cross-encodes those hits and keeps **top_n_context** (usually 3).
4. **Prompt Assembler** injects only those chunks into a strict system prompt.
5. **API LLM** generates a draft response.
6. **Verifier** checks each sentence against provided chunks → drop/flag unsupported lines.
7. **Response** returns the final answer + citations + support flag.

**Key properties**
- Answers are grounded in retrieved context with inline citations.
- If evidence is insufficient → reply “I don’t have that in my knowledge base.”
- Retrieval quality (chunking, metadata, reranking) is prioritized over prompt tricks.

## 2) Components

- **FastAPI App**: `app/main.py`  
  Hosts `/answer`, `/ingest`, `/health`. Uses Pydantic schemas.

- **Retriever**: `app/rag/retriever.py`  
  - Embeds queries with `EMB_MODEL`.  
  - Queries vector store at `CHROMA_PATH` (Chroma by default).  
  - Returns `top_k` hits with `{doc_id, title, section, line_range, text}`.

- **Reranker (optional)**: `app/rag/reranker.py`  
  Cross-encoder that reorders the initial hits and picks the **top_n_context** (e.g., 3).

- **Prompting**: `app/rag/prompt.py`  
  - System prompt with strict grounding rules.  
  - User prompt contains the question only.  
  - Context block contains exactly the selected chunks (with IDs).

- **Generator**: `app/rag/answers.py`  
  Calls the API LLM (`GEN_PROVIDER`, `GEN_MODEL`) with low temperature, returns text + structured citations.

- **Verifier**: `app/rag/verify.py`  
  Splits the draft into sentences, checks support against included chunks, flags/removes unsupported claims.

- **Ingest**: `app/ingest.py`  
  Ingests files/crawler output → chunk → embed → upsert to vector DB. Persists under `/data` (or `$CHROMA_PATH`).

- **Crawler (optional)**: `app/crawl.py`  
  Site-specific scraping → normalized documents → calls ingest.

## 3) API Surface

### POST `/answer`

**Request**
```json
{
  "question": "string",
  "n_results": 8,
  "filters": { "source": "policy", "lang": "he" }
}
```

**Response**
```json
{
  "answer": "string",
  "citations": [
    { "id": "doc-42", "title": "Refund Policy", "loc": "§3.2 lines 10–18" }
  ],
  "supported": true,
  "used_chunks": 3,
  "latency_ms": 412
}
```

### POST `/ingest`

**Request**
```json
{
  "documents": [
    {
      "id": "doc-42",
      "text": "full text here ...",
      "meta": { "title": "Refund Policy", "lang": "en", "source": "policy" }
    }
  ]
}
```

**Response**
```json
{ "ok": true, "upserted": 1 }
```

### GET `/health`

**Response**
```json
{ "ok": true }
```

## 4) Retrieval Spec

- **Chunking**: 500–800 tokens, 50–100 overlap. Preserve headings and stable IDs (`doc_id`, `section`, `line_range`).  
- **Embeddings**: CPU-friendly sentence/paragraph model (configurable by `EMB_MODEL`).  
- **top_k**: default 8 (tunable).  
- **Filters**: support metadata filters (e.g., `source`, `lang`, `doc_type`).  
- **Reranker**: optional cross-encoder (e.g., MiniLM) to re-order to **top_n_context** (default 3).  
- **Context for LLM**: only **top_n_context** chunks (avoid prompt bloat → better grounding).

## 5) Prompt Contract

**System (concise & strict)**  
You must answer only from the provided Context.  
If information is missing, reply exactly: “I don’t have that in my knowledge base.”  
Cite each factual sentence with `[doc_id:section]`. Do not invent citations.

**User**  
`{question}`

**Context**
```
[doc_id:section] {chunk_text}
[doc_id:section] {chunk_text}
[doc_id:section] {chunk_text}
```

**LLM parameters**: `temperature=0.2`, `max_tokens≈800` (configurable).

## 6) Environment & Config

Set via `.env` and validated in `app/utils/env.py`.

- `CHROMA_PATH=/data/chroma`  
- `EMB_MODEL=sentence-transformers/all-MiniLM-L6-v2`  
- `RERANKER_MODEL=cross-encoder/ms-marco-MiniLM-L-6-v2` (optional)  
- `GEN_PROVIDER=openai|anthropic|...`  
- `GEN_MODEL=gpt-4.1-mini` (example)  
- `GEN_API_KEY=***`  
- `TOP_K=8`  
- `TOP_N_CONTEXT=3`  
- `MAX_TOKENS=800`  
- `TEMPERATURE=0.2`

Fail fast if any required var is missing.

## 7) Docker & Compose

- **api**: Python 3.12, serves FastAPI; mount persistent data under `/data`.  
- **web**: Alpine/nginx (no Python).  
- **vector store**: Chroma on local volume.

**Notes**
- Ensure `/data` is writable by the container user, or bind `.data` → `/data`.  
- Do not run Python inside `web`. Use `api` for Python.

## 8) Error Handling & Guardrails

- If no supporting chunks above a confidence threshold → return “I don’t have that in my knowledge base.”  
- Timeouts from provider → retry with backoff (short budget), then fail with 5xx JSON explaining `provider_timeout`.  
- Never emit PII or secrets from context; redact in logs.

## 9) Observability

Structured logs (JSON) with:
- `request_id`, `question`, `hits`, `reranked`, `used_chunks`
- `model`, `prompt_tokens`, `completion_tokens`, `latency_ms`
- error fields (`type`, `provider`, `retry_count`)

(Optional: metrics endpoint or log scraping for dashboards.)

## 10) Testing & Evaluation

- **Unit tests**
  - Retriever: given canned data, returns expected hits.  
  - Reranker: improves target ordering on fixtures.  
  - Prompt assembly: includes only **top_n_context** with correct IDs.  
  - Verifier: marks unsupported sentences correctly.

- **Eval set**
  - 30–100 Q/A pairs with gold citations.  
  - Metrics: Recall@3 and % supported sentences ≥ target.

## 11) Security & Privacy

- Keep `GEN_API_KEY` and secrets out of logs.  
- Optional redaction layer for context.  
- Respect document-level ACLs if added later (filter in retriever).

## 12) Reference Directory Layout (canonical)

```
app/
  main.py
  schemas.py
  rag/
    retriever.py
    reranker.py
    prompt.py
    answers.py
    verify.py
  ingest.py
  crawl.py
  utils/
    env.py
    logging.py
docker/
  Dockerfile.api
  Dockerfile.web
docs/
  ARCHITECTURE.md
  PROMPTS.md
requirements.txt
docker-compose.yml
.env
.cursorignore
```
