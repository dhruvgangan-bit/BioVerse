# 🧬 BioVerse — AI Biology & Medical Research Assistant

BioVerse is a specialized AI research assistant powered by Retrieval-Augmented Generation (RAG). It ingests, vectorizes, and analyzes peer-reviewed literature from open-access scientific repositories (Europe PMC, arXiv, and direct PDFs) to provide accurate, grounded answers to complex biology and medical science questions.

---

## ✨ Features

- **Grounded Scientific Q&A**: Answers are generated strictly using retrieved literature with citation context.
- **Automated Literature Ingestion**: Scrapes open-access PDFs from Europe PMC and arXiv with rate-limiting and bot-protection bypass.
- **Dedicated Scraper & Library UI**: Multi-page dashboard with real-time knowledge base statistics, scrape timestamps, chunk preview inspector, and document deletion.
- **Local SQLite & NumPy Vector Store**: Zero-dependency vector similarity search running locally with cosine distance calculations.
- **Dual LLM & Embedding Support**: Integrated with Google Gemini (`gemini-2.5-flash`, `gemini-embedding-001`) and Groq (`llama-3.3-70b-versatile`).
- **Real-Time Streaming Responses**: Fast, token-by-token response streaming using Server-Sent Events (SSE).

---

## 🏗️ Project Architecture

```
BioVerse/
├── backend/
│   ├── data/                 # Local SQLite database & vector store (auto-generated)
│   ├── pipeline/
│   │   ├── sources/          # Europe PMC, arXiv, and direct PDF ingestors
│   │   ├── chunker.py        # Recursive token-aware document chunking
│   │   ├── embedder.py       # Batched vector embedding generator
│   │   ├── extractor.py      # PDF text extraction with PyMuPDF
│   │   ├── scraper.py        # Ingestion orchestrator & candidate buffer
│   │   └── store.py          # Local SQLite vector database
│   ├── rag/
│   │   ├── generator.py      # Multi-provider streaming LLM answer generator
│   │   ├── prompt.py         # Grounded prompt templates & persona
│   │   └── retriever.py      # Similarity search & context assembly
│   ├── routes/               # FastAPI endpoints (/health, /api/chat, /api/scrape, /api/documents)
│   ├── config.py             # App configuration and environment settings
│   └── main.py               # FastAPI application entrypoint
├── frontend/
│   ├── app.py                # Main BioVerse chat interface (Streamlit)
│   └── pages/
│       └── 1_📄_Scraper.py   # Dedicated Scraper & Knowledge Library dashboard
└── supabase/                 # Optional PostgreSQL / pgvector migrations
```

---

## 🚀 Getting Started

### 1. Prerequisites
- Python 3.10+
- Google Gemini API Key and/or Groq API Key

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the `backend/` directory:
```ini
GEMINI_API_KEY=your_gemini_api_key_here
GROQ_API_KEY=your_groq_api_key_here
LLM_PROVIDER=gemini
DATABASE_PATH=data/biogpt.db
```

Start the FastAPI backend:
```bash
python -m uvicorn main:app --reload --port 8000
```

### 3. Frontend Setup
In a new terminal:
```bash
cd frontend
streamlit run app.py
```

Open `http://localhost:8501` in your browser.

---

## 📄 License
MIT License
