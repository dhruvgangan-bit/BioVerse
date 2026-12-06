import datetime
from typing import Dict, List

import requests
import streamlit as st
from access import require_access

# Page configuration
st.set_page_config(
    page_title="BioVerse - Knowledge Library",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="collapsed",
)

require_access()
st.markdown("[Back to public chat](/)")

# Custom Dark Theme Styling
st.markdown(
    """
    <style>
    /* Completely hide sidebar and collapse toggle on scraper page */
    [data-testid="stSidebar"] { display: none !important; }
    [data-testid="collapsedControl"] { display: none !important; }
    [data-testid="stSidebarNav"] { display: none !important; }
    section[data-testid="stSidebar"] { width: 0px !important; display: none !important; }
    .main { background-color: #0b0f19; }
    .stApp { background-color: #0b0f19; color: #e6edf3; }
    .source-badge {
        display: inline-block;
        padding: 3px 8px;
        font-size: 11px;
        font-weight: 600;
        border-radius: 6px;
        text-transform: uppercase;
        margin-right: 6px;
    }
    .badge-arxiv { background-color: #722f37; color: #ffccd5; }
    .badge-pmc { background-color: #1e3a5f; color: #bee3f8; }
    .badge-manual { background-color: #2d3748; color: #e2e8f0; }
    .metric-card {
        background: #161b26;
        border: 1px solid #2d3748;
        border-radius: 10px;
        padding: 14px 18px;
        text-align: center;
    }
    .metric-number { font-size: 24px; font-weight: bold; color: #63b3ed; }
    .metric-label { font-size: 12px; color: #a0aec0; text-transform: uppercase; letter-spacing: 0.5px; }
    .doc-card {
        background: #131a2a;
        border: 1px solid #233044;
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 8px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Backend API URL
BACKEND_URL = "http://localhost:8000"
CONNECT_TIMEOUT_SECONDS = 10


def fetch_documents() -> Dict:
    try:
        res = requests.get(f"{BACKEND_URL}/api/documents", timeout=CONNECT_TIMEOUT_SECONDS)
        if res.ok:
            return res.json()
        return {"documents": [], "stats": {"documents": 0, "chunks": 0, "total_words": 0}}
    except Exception:
        return {"documents": [], "stats": {"documents": 0, "chunks": 0, "total_words": 0}}


def fetch_document_chunks(doc_id: int) -> List[Dict]:
    try:
        res = requests.get(f"{BACKEND_URL}/api/documents/{doc_id}/chunks", timeout=CONNECT_TIMEOUT_SECONDS)
        if res.ok:
            return res.json().get("chunks", [])
        return []
    except Exception:
        return []


def delete_single_document(doc_id: int) -> bool:
    try:
        res = requests.delete(f"{BACKEND_URL}/api/documents/{doc_id}", timeout=CONNECT_TIMEOUT_SECONDS)
        return res.ok
    except Exception:
        return False


def clear_entire_database() -> bool:
    try:
        res = requests.delete(f"{BACKEND_URL}/api/documents", timeout=CONNECT_TIMEOUT_SECONDS)
        return res.ok
    except Exception:
        return False


# ==============================================================================
# Main Page Header & Metrics
# ==============================================================================
st.title("📄 Knowledge Library")
st.caption("Browse and manage the sources stored in BioVerse.")

doc_data = fetch_documents()
docs = doc_data.get("documents", [])
stats = doc_data.get("stats", {"documents": 0, "chunks": 0, "total_words": 0})

m1, m2, m3 = st.columns(3)
with m1:
    st.markdown(
        f"""<div class="metric-card">
            <div class="metric-number">📄 {stats.get('documents', 0)}</div>
            <div class="metric-label">Stored Papers</div>
        </div>""",
        unsafe_allow_html=True,
    )
with m2:
    st.markdown(
        f"""<div class="metric-card">
            <div class="metric-number">🧩 {stats.get('chunks', 0)}</div>
            <div class="metric-label">Indexed Chunks</div>
        </div>""",
        unsafe_allow_html=True,
    )
with m3:
    st.markdown(
        f"""<div class="metric-card">
            <div class="metric-number">📝 {stats.get('total_words', 0):,}</div>
            <div class="metric-label">Total Words</div>
        </div>""",
        unsafe_allow_html=True,
    )

st.write("")

st.subheader(f"Stored Papers ({len(docs)})")

if not docs:
    st.info("No papers stored in the library yet.")
else:
    # Search & Filter Bar
    filter_query = st.text_input("🔎 Search library by title or keyword:", placeholder="Type to filter stored papers...").strip().lower()

    filtered_docs = [
        d for d in docs
        if not filter_query or filter_query in (d.get("title") or "").lower() or filter_query in d.get("source", "").lower()
    ]

    st.caption(f"Showing {len(filtered_docs)} of {len(docs)} stored papers")

    for doc in filtered_docs:
        doc_id = doc["id"]
        title = doc.get("title") or f"Document #{doc_id}"
        source = doc.get("source", "unknown")
        scraped_at = doc.get("scraped_at", "")
        chunks_count = doc.get("chunk_count", 0)
        words_count = doc.get("total_words", 0)
        url = doc.get("url", "#")

        formatted_time = scraped_at
        try:
            dt = datetime.datetime.fromisoformat(scraped_at.replace("Z", "+00:00"))
            formatted_time = dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            pass

        badge_class = f"badge-{source.lower()}" if source.lower() in ["arxiv", "pmc", "manual"] else "badge-manual"

        with st.container():
            st.markdown(
                f"""
                <div class="doc-card">
                    <div style="font-weight: 600; font-size: 15px; margin-bottom: 6px; color: #edf2f7;">
                        <span class="source-badge {badge_class}">{source}</span> {title}
                    </div>
                    <div style="font-size: 12px; color: #a0aec0; margin-bottom: 4px;">
                        📅 <b>Scraped:</b> {formatted_time} &nbsp;|&nbsp; 🧩 <b>Chunks:</b> {chunks_count} ({words_count:,} words)
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

            col_actions, col_delete = st.columns([5, 1])
            with col_actions:
                with st.expander(f"🔍 Inspect Indexed Chunks for Document #{doc_id}"):
                    chunks = fetch_document_chunks(doc_id)
                    if not chunks:
                        st.write("No chunk previews available.")
                    else:
                        for c in chunks:
                            st.markdown(f"**Chunk #{c['chunk_index'] + 1}** ({c['word_count']} words):")
                            st.text(c['content'])
                            st.divider()
                    st.markdown(f"[🔗 Open Original Source Paper]({url})")

            with col_delete:
                if st.button("🗑️ Delete", key=f"del_doc_{doc_id}", help="Delete this paper and its vectors"):
                    if delete_single_document(doc_id):
                        st.success(f"Deleted #{doc_id}")
                        st.rerun()
                    else:
                        st.error("Delete failed")

    st.write("---")
    with st.expander("⚠️ Database Reset & Wipe All Data"):
        st.warning("This will permanently erase all papers and vector embeddings from your local database.")
        confirm_wipe = st.checkbox("I confirm that I want to wipe all stored data.", key="confirm_wipe_db")
        if st.button("🚨 Wipe Entire Database", type="secondary", disabled=not confirm_wipe):
            if clear_entire_database():
                st.success("All documents and embeddings have been wiped clean!")
                st.rerun()
            else:
                st.error("Failed to wipe database.")
