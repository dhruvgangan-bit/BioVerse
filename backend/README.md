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
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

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
