import datetime
import json
from typing import Dict, List, Optional

import requests
import streamlit as st
from access import require_access

# Page configuration
st.set_page_config(
    page_title="BioVerse - Bio-AI Research Assistant",
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

require_access()

# Custom Dark Theme Styling
st.markdown(
    """
    <style>
    /* Hide default Streamlit multi-page sidebar navigation */
    [data-testid="stSidebarNav"] { display: none !important; }
    .main { background-color: #0b0f19; }
    .stApp { background-color: #0b0f19; color: #e6edf3; }
    .stChatMessage { border-radius: 12px; margin-bottom: 12px; }
    .sidebar-stats {
        background: #161b26;
        border: 1px solid #2d3748;
        border-radius: 8px;
        padding: 12px;
        margin-top: 10px;
        margin-bottom: 15px;
    }
    .scraper-btn-link {
        display: block;
        text-align: center;
        padding: 11px 16px;
        background: linear-gradient(135deg, #1e3a5f 0%, #2b6cb0 100%);
        color: #ffffff !important;
        border-radius: 8px;
        text-decoration: none !important;
        font-weight: 600;
        font-size: 14px;
        margin-top: 8px;
        margin-bottom: 14px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        transition: all 0.2s ease;
    }
    .scraper-btn-link:hover {
        background: linear-gradient(135deg, #2b6cb0 0%, #3182ce 100%);
        box-shadow: 0 4px 10px rgba(0,0,0,0.4);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# Initialize session state
if "messages" not in st.session_state:
    st.session_state.messages = []

# Backend API URL
BACKEND_URL = "http://localhost:8000"
CONNECT_TIMEOUT_SECONDS = 10
CHAT_READ_TIMEOUT_SECONDS = 120


def backend_error_message(response: requests.Response) -> str:
    try:
        detail = response.json().get("detail")
    except ValueError:
        detail = response.text.strip()[:300]
    return f"Backend error ({response.status_code}): {detail or 'Request failed'}"


def fetch_documents() -> Dict:
    try:
        res = requests.get(f"{BACKEND_URL}/api/documents", timeout=CONNECT_TIMEOUT_SECONDS)
        if res.ok:
            return res.json()
        return {"documents": [], "stats": {"documents": 0, "chunks": 0, "total_words": 0}}
    except Exception:
        return {"documents": [], "stats": {"documents": 0, "chunks": 0, "total_words": 0}}


def send_message(question: str) -> Optional[Dict]:
    try:
        response = requests.post(
            f"{BACKEND_URL}/api/chat",
            json={"question": question},
            stream=True,
            timeout=(CONNECT_TIMEOUT_SECONDS, CHAT_READ_TIMEOUT_SECONDS),
        )
        if response.ok:
            return {"stream": response.iter_lines(), "response": response}
        error = backend_error_message(response)
        response.close()
        return {"error": error}
    except requests.Timeout:
        return {"error": "The backend took too long to respond. Please try again."}
    except requests.RequestException as exc:
        return {"error": f"Could not reach backend: {exc}"}


# ==============================================================================
# Sidebar Navigation Menu
# ==============================================================================
with st.sidebar:
    st.title("🧬 BioVerse")
    st.caption("AI Biology & Medical Research Assistant")

    st.write("")
    # Single new-tab button named "📄 Scraper & Library"
    st.markdown(
        """
        <a href="/Scraper" target="_self" class="scraper-btn-link">
            📄 Scraper & Library ↗
        </a>
        """,
        unsafe_allow_html=True,
    )

    st.write("---")

    # Live Storage Status in Sidebar
    doc_data = fetch_documents()
    stats = doc_data.get("stats", {"documents": 0, "chunks": 0, "total_words": 0})
    st.markdown(
        f"""
        <div class="sidebar-stats">
            <div style="font-size: 13px; font-weight: 600; color: #a0aec0; margin-bottom: 6px;">📊 KNOWLEDGE BASE</div>
            <div style="font-size: 14px; color: #e2e8f0;">📄 <b>{stats.get('documents', 0)}</b> Stored Papers</div>
            <div style="font-size: 14px; color: #e2e8f0;">🧩 <b>{stats.get('chunks', 0)}</b> Indexed Chunks</div>
            <div style="font-size: 14px; color: #e2e8f0;">📝 <b>{stats.get('total_words', 0):,}</b> Words</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if st.button("🧹 Clear Chat History", use_container_width=True):
        st.session_state.messages = []
        st.rerun()


# ==============================================================================
# Main Chat Area
# ==============================================================================
st.title("🧬 BioVerse")
st.caption("Ask biology and medical questions grounded in scientific literature.")

st.divider()

# Render chat history
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

# Chat input
user_input = st.chat_input("Ask a biology or medical science question...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.spinner("Searching literature and thinking..."):
        result = send_message(user_input)

        if "error" in result:
            st.error(result["error"])
            st.session_state.messages.append({"role": "assistant", "content": result["error"]})
        else:
            assistant_response = ""
            with st.chat_message("assistant"):
                message_placeholder = st.empty()

            stream_error = None
            try:
                for line in result["stream"]:
                    if not line:
                        continue
                    line = line.decode("utf-8")
                    if not line.startswith("data: "):
                        continue
                    data = json.loads(line[6:])
                    if "token" in data:
                        assistant_response += data["token"]
                        message_placeholder.write(assistant_response)
                    elif "error" in data:
                        stream_error = data["error"]
                        break
            except Exception as exc:
                stream_error = f"The answer stream failed: {exc}"
            finally:
                result["response"].close()

            if stream_error:
                st.error(stream_error)
                assistant_response = stream_error

            st.session_state.messages.append({
                "role": "assistant",
                "content": assistant_response,
            })

    st.rerun()

