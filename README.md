# BioVerse

BioVerse is an AI biology study helper for students in India, including Class 11–12 and first-year college students. The current prototype searches a source library and asks an AI model to explain the retrieved material in simple, Class 11–12-level language.

## What works today

- A Streamlit chat interface sends questions to a Python FastAPI backend and displays streamed answers.
- Supabase stores documents and text chunks; pgvector searches their embeddings for relevant context. By default, up to five matching chunks are retrieved.
- Google Gemini creates embeddings. Answers can be generated with Gemini or Groq.
- A scraper/library page can discover PDFs from Europe PMC and arXiv or accept PDF URLs, and show stored documents and chunks.
- A command-line importer can add Markdown sources along with author, source link, and licence metadata.

The model is prompted to use retrieved material and cite it in plain language, but citations are not yet a reliable linked source list. Check answers against the original sources. Accurate page and section citations are planned.

The Streamlit prototype runs the existing chat. The Next.js browser demo in `web/` shows sample study questions and references. A 3D viewer is planned, with the AI controlling pre-built viewer actions.

## Hosted prototype and testing

The first hosted milestone is a static demo with sample answers. It needs no API keys or running backend. In Cloudflare Pages, set the root directory to `web`, the build command to `npm run build`, and the output directory to `out`. For a manual deploy, run `npm ci` and `npm run build` from `web`, then use Cloudflare Pages Direct Upload with the generated `web/out` folder. Check that the three topic buttons show their own answers and references on the hosted link.

Before enabling live chat for school students, choose both an embedding service and an answer service whose terms permit the intended audience. The current Gemini developer API terms prohibit use in apps aimed at or likely to be used by under-18s, including when Gemini is only used for search embeddings. Keep the existing Supabase content and check whether a replacement embedding model requires rebuilding the search index before migration.

1. **Deploy BioVerse and share a browser link.** Build and deploy the Next.js frontend and FastAPI backend from the repository. Connect them to the existing Supabase project and keep API keys on the hosted backend. Give testers a stable HTTPS link. Verify from another device with both local servers stopped that chat returns an answer with sources.
2. **Prepare for a small, invite-only test.** Check the active Gemini and answer-provider quotas. Measure token use for typical questions and test four simultaneous users before sharing the link. Set per-tester limits based on measured usage, pace Markdown imports so they do not crowd out chat, and show a clear message when a provider quota is reached.
3. **Add a suggestions system later.** Once the more developed prototype is ready, let testers submit suggestions from inside BioVerse.

## Planned source workflow

- **Standalone cleanup script.** Run it on a parsed Markdown (`.md`) file when the opening pages contain clutter. Preview where the main text starts, adjust the cut if needed, and save a cleaned copy. Keep the original file and retain the source title, author, link, and licence.
- **Automatic import in Next.js.** Upload a finished `.md` file with its source details through **Upload final source**. The upload itself starts the import. The hosted FastAPI backend validates the metadata and licence, then uses the existing Markdown importer to chunk the text, create embeddings, and save the searchable chunks and source record in Supabase. Show **Importing**, **Ready**, **Already imported**, or a clear failure message. Make retries safe so interrupted or repeated uploads cannot create duplicate chunks.

You decide when a file is ready to upload. The import accepts Markdown cleaned by hand or by the standalone script.

## Project structure

```text
backend/                    FastAPI application
  pipeline/                 Source ingestion, chunking, embeddings and Supabase storage
  rag/                      Retrieval, prompts and answer generation
  routes/                   Health, chat, scrape and document endpoints
  scripts/import_markdown.py  Markdown source importer
frontend/                   Streamlit chat and scraper/library prototype
web/                        Next.js static study demo
supabase/migrations/        Database schema and migration scripts
```

## Setup on Windows using Command Prompt

### 1. Prerequisites

- Python 3.10 or later and a Supabase project.
- A Gemini API key for embeddings, even when Groq is used for answers.
- A Groq API key if `LLM_PROVIDER=groq`.

### 2. Set up the backend

Open CMD in the project folder:

```cmd
cd backend
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
copy .env.example .env
```

Edit `backend\.env` and set `SUPABASE_URL`, `SUPABASE_SERVICE_KEY`, `GEMINI_API_KEY`, and `LLM_PROVIDER`. Set `GROQ_API_KEY` if using Groq. Keep keys private and never commit the `.env` file. The service key belongs on the backend only.

For a new Supabase database, run `supabase/migrations/001_init_pgvector.sql` in the Supabase SQL Editor, followed by `003_add_source_metadata.sql`. Migration `002_enable_rls.sql` enables row-level security on older databases that were created before it was included in `001`. Migration `004_align_documents_schema.sql` is for the older `documents` table with `content` and `embedding` columns; it is not needed for a fresh schema. Review migrations before applying them to an existing database.

Start the backend:

```cmd
python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Restart the backend after editing Python files. Add `--reload` when you want automatic restarts during development.

Leave this window open. Visit `http://localhost:8000/health` and check that `database_ready` is `true`. The `document_count` and `chunk_count` show what is in the configured Supabase project. API documentation is at `http://localhost:8000/docs`.

### 3. Set up the frontend

Open a second CMD window in the project folder:

```cmd
cd frontend
py -m venv .venv
.venv\Scripts\activate.bat
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open `http://localhost:8501` and ask a question covered by a source in your library. The frontend expects the backend at `http://localhost:8000`.

## Adding sources

The library page can scrape sources, and the Markdown importer can process an existing `.md` file. The importer splits the text into chunks and creates embeddings before saving them to Supabase. Run it from the activated `backend` environment:

```cmd
python scripts\import_markdown.py --file "C:\path\to\source.md" --title "Source title" --author "Author name" --source-url "https://example.com/source" --licence "Public Domain" --source-id "unique-source-id"
```

Replace the example values with the verified source details. Record the link, author and licence for each source; do not add non-commercial (NC) material. The scraper does not currently enforce all of these metadata and licence requirements automatically, so check them before ingestion. Gemini embedding quotas may slow large imports.

## Main API endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Backend configuration, database readiness and counts |
| POST | `/api/chat` | Stream an answer to a question |
| POST | `/api/scrape` | Discover and ingest PDFs |
| GET | `/api/documents` | List documents and library statistics |
| GET | `/api/documents/{document_id}/chunks` | View a document's chunks |
| DELETE | `/api/documents/{document_id}` | Delete a document and its chunks |
| DELETE | `/api/documents` | Delete all documents and chunks |

Document deletion affects the configured Supabase project. Use the API documentation for request details.
