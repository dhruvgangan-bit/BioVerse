# BioGPT RAG Backend

Modular FastAPI backend for biomedical PDF ingestion, vector search, and streaming Q&A.

## Setup

1. Create a virtual environment and install dependencies:

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

2. Copy `.env.example` to `.env` and fill in your keys.

   Set `CORS_ORIGINS` to a comma-separated list of frontend origins. For local
   Streamlit, use `http://localhost:8501`; add the deployed frontend URL before
   deploying the backend.

3. Run the Supabase migration in [`../supabase/migrations/001_init_pgvector.sql`](../supabase/migrations/001_init_pgvector.sql) via the Supabase SQL Editor.

4. Start the server:

```bash
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Restart the backend after editing Python files. Add `--reload` when you want automatic restarts during development.

## API

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Service health and config status |
| POST | `/api/scrape` | Ingest PDFs by topic query and/or manual URLs |
| POST | `/api/chat` | Stream a RAG answer (SSE) for a biology question |

### Scrape example

```json
POST /api/scrape
{
  "query": "CRISPR gene editing",
  "urls": ["https://arxiv.org/pdf/2301.00001.pdf"],
  "max_papers": 5
}
```

### Chat example

```json
POST /api/chat
{
  "question": "How does CRISPR target specific DNA sequences?"
}
```

Response: `text/event-stream` with JSON events `{ "token": "..." }`, then `{ "done": true }`.

## Pipeline modules

- `pipeline/extractor.py` — PyMuPDF text extraction and cleaning
- `pipeline/chunker.py` — 500-word chunking with overlap
- `pipeline/embedder.py` — Gemini `text-embedding-004`
- `pipeline/store.py` — Supabase pgvector storage and search
- `pipeline/sources/` — arXiv, PMC, manual URL discovery
- `pipeline/scraper.py` — end-to-end ingestion orchestrator
- `rag/` — retrieval, prompt building, Groq/Gemini streaming
## Switching library search to Cloudflare BGE-M3

The model is [BGE-M3 by BAAI](https://huggingface.co/BAAI/bge-m3), licensed under MIT and served through [Workers AI](https://developers.cloudflare.com/workers-ai/models/bge-m3/). The answer provider is configured separately with `LLM_PROVIDER`.

Set `LLM_PROVIDER=cloudflare` to write answers with [Gemma 4 26B by Google](https://developers.cloudflare.com/workers-ai/models/gemma-4-26b-a4b-it/). It uses the same Workers AI credentials as BGE-M3. Restart the backend and ask a question covered by your indexed sources to test the streaming answer.

1. Apply `supabase/migrations/005_add_bge_m3_search.sql` in the Supabase SQL Editor. It creates a separate vector column and index. Your source text and existing vectors stay in place.
2. Set `CLOUDFLARE_ACCOUNT_ID` and `CLOUDFLARE_API_TOKEN` privately in `backend/.env` or in the hosting dashboard. Use a Workers AI token scoped to the account.
3. From `backend`, run `python scripts/backfill_bge_m3.py --document-id YOUR_DOCUMENT_ID --limit 50`, replacing `YOUR_DOCUMENT_ID` with a known source ID. For an isolated test backend, set `EMBEDDING_PROVIDER=cloudflare`, restart it, and ask questions covered by the indexed passages. `/health` reports the selected embedding provider. `BGE_M3_SIMILARITY_THRESHOLD` can be tuned using the pilot results.
4. Run `python scripts/backfill_bge_m3.py` for the full library. If it stops, rerun it to resume. Pause source imports before the final pass and verify `SELECT count(*) FROM public.chunks WHERE embedding_bge_m3 IS NULL;` returns zero. Set `EMBEDDING_PROVIDER=cloudflare` for the backend and import jobs, restart, and test chat and a new source import. New imports then write BGE-M3 vectors. Keep imports paused until the switch so older jobs do not add unindexed chunks.
