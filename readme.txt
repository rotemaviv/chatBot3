# Pharma‑Tamar Chatbot (Self‑Hosted RAG)

Production‑ready chatbot that answers in **Hebrew** about Pharma‑Tamar’s products, blends and company info, grounded strictly in your site content and PDFs. Stack: **FastAPI** + **ChromaDB** + **OpenAI** + minimal web widget.

---
## ✨ Features
- **RAG** with citations (URL/title per answer)
- **Hebrew prompt safety** (medical guardrails; not medical advice)
- **Crawler** for pharma‑tamar.com sections (products/categories/blog/plants/about)
- **PDF ingestion** for official leaflets (text‑based PDFs)
- **Handoff to human agent** (WhatsApp / email) with auto‑recommendation on low confidence
- **Dockerized**; one‑command run, healthcheck, env‑controlled CORS & bearer auth
- **Scripts** for local dev and reindexing

---
## 📦 Repo Layout
```
app/
  __init__.py
  crawl.py        # async site crawler → data/html
  ingest.py       # build embeddings → Chroma (data/chroma)
  retriever.py    # vector search
  generation.py   # LLM prompting (Hebrew)
  main.py         # FastAPI app (/chat, /config, /health, /public/*)
  schemas.py, utils.py
public/
  chat.html       # simple client
  embed-snippet.html
scripts/
  run_local.sh    # local dev flow
  reindex.sh      # re-crawl/re-index helpers
Dockerfile
docker-compose.yml
requirements.txt
.env.example
```

---
## 🚀 Quick Start (Local)
1. **Clone** and create `.env` from `.env.example`.
2. Set `OPENAI_API_KEY` (and optional `AGENT_WHATSAPP` / `AGENT_EMAIL`).
3. Run:  
   ```bash
   bash scripts/run_local.sh
   ```
4. Open **http://localhost:8000/public/chat.html**.

> First run will **crawl** the site (if `data/html` is empty) and **ingest** into Chroma.

---
## 🐳 Docker Deployment
```bash
docker compose up --build -d
```
- App available at `:8000` (configure reverse proxy/HTTPS separately)
- Health endpoint: `GET /health`
- Static client: `GET /public/chat.html`

### Reverse Proxy (Nginx, example)
```nginx
server {
  listen 443 ssl http2;
  server_name bot.pharma-tamar.com;

  # ssl_certificate/ssl_certificate_key ...

  location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_set_header Host $host;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}
```

---
## 🔐 Security & Privacy
- **Bearer token** (optional): set `API_BEARER_TOKEN` in `.env`. Client must send `Authorization: Bearer <token>` to `/chat`.
- **CORS**: set `CORS_ORIGINS` (comma‑separated or `*` for dev).
- **PII**: the bot is informative only; do **not** store personal/medical data. No user persistence is implemented.
- **Model safety**: responses include a medical disclaimer; sensitive questions recommend handoff to a human.

---
## 🧠 RAG Flow
1. **crawl.py** → saves HTML under `data/html` (allowed sections allow‑list)
2. **ingest.py** → cleans + chunks text; creates embeddings with `text-embedding-3-large`; stores in **Chroma**
3. **/chat** → retrieve top‑K chunks + generate Hebrew answer with citations using `CHAT_MODEL`

Environment knobs:
- `CHUNK_SIZE`, `CHUNK_OVERLAP`, `TOP_K`
- `EMBED_MODEL`, `CHAT_MODEL`

---
## 📲 Handoff to Human
- Configure `AGENT_WHATSAPP` (E.164 without `+`) or `AGENT_EMAIL`.
- The web client exposes a **“שוחח עם נציג”** button and auto‑suggests handoff when confidence is low (few/no sources or wording indicates uncertainty).

---
## 🔧 Endpoints
- `GET /` → service info
- `GET /health` → healthcheck
- `GET /config` → `{ whatsapp, email }` for the client
- `POST /chat` → `{ answer, sources[], handoff_recommended }`  
  **Body**: `{ message: string, history?: string[] }`

---
## 🧪 Testing Checklist
- [ ] Crawl finds ≥ X product pages, ≥ Y category pages
- [ ] Ingest creates ≥ N chunks (sanity vs. site size)
- [ ] `/chat` answers include relevant sources (URLs/titles)
- [ ] **Guardrail** text present in system prompt; dosage/interaction queries trigger handoff_recommended
- [ ] CORS behaves per `CORS_ORIGINS`
- [ ] Bearer token enforced when enabled
- [ ] **Hebrew text** renders RTL and punctuation correctly

### Smoke Tests
```bash
curl -s http://localhost:8000/health
curl -s http://localhost:8000/config
curl -s -X POST http://localhost:8000/chat \
  -H 'Content-Type: application/json' \
  -d '{"message":"מה זה תערובת אנרג׳י?"}'
```

---
## 📈 KPIs / Ops
- Answer groundedness (answers with ≥1 source)
- Handoff rate & resolution time
- Median latency (retrieval + generation)
- User satisfaction (thumbs up/down in future UI)

---
## 🧹 Content Refresh
- **One‑shot reindex**: `bash scripts/reindex.sh`  
- **Force re‑crawl**: `bash scripts/reindex.sh --recrawl`  
- **Clean index**: `bash scripts/reindex.sh --clean`

> Consider a nightly CRON in production (e.g., GitHub Actions or server cron) to re‑crawl key sections.

---
## 🛠 Troubleshooting
- **Few or wrong sources?**  
  Increase `CRAWL_MAX_PAGES`, ensure allow‑list covers products/categories; re‑crawl.
- **Empty answers?**  
  Check `OPENAI_API_KEY`, model names, network egress, and API quotas.
- **PDFs ignored?**  
  Ensure they are **text‑based** (not scanned). If scanned, integrate OCR (e.g., Tesseract) in a later iteration.
- **CORS errors in production?**  
  Set `CORS_ORIGINS=https://pharma-tamar.com,https://www.pharma-tamar.com`.

---
## 🔭 Roadmap (Pro Edition)
- Admin UI to review answers & tweak sources
- Source priority (official PDFs > blog > category)
- Structured answers for specific product schemas
- Analytics dashboard (answer rate, handoff, latency)
- Multilingual (HE/EN) auto‑detect
- Role‑based access & audit logs

---
## 📜 License & Ownership
Source code copyright © Pharma‑Tamar.  
You are free to deploy internally and sell the bot as a service license to the company per your commercial agreement.
