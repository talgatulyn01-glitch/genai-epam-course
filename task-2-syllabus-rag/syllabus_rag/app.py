"""Streamlit UI (project requirement #7).

  streamlit run syllabus_rag/app.py

Shows the whole pipeline, not just the answer: which filters were applied,
which chunks were placed in the context window with their scores and
languages, whether a chunk is flagged as containing text addressed to an AI
model, and the retrieval/generation split of the latency. The sidebar can turn
retrieval off entirely, which is the clearest way to show what RAG contributes.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from syllabus_rag.config import settings  # noqa: E402
from syllabus_rag.rag import RagPipeline  # noqa: E402
from syllabus_rag.vectordb import QdrantStore  # noqa: E402

st.set_page_config(page_title="Syllabus RAG", page_icon=":books:", layout="wide")

EXAMPLES = [
    "Which of my courses let me use ChatGPT, and under what conditions?",
    "How many classes can I miss in Kazakh cinema before I fail?",
    "What do I have due every Friday?",
    "What percentage do I need for an A- in each course?",
    "Қазақ киносы курсында апталық эссе қанша сөз болуы керек?",
    "Do any of my classes clash in the timetable?",
    "When is the Kazakh cinema midterm exam?",
    "What is the weather in Astana tomorrow?",
]


@st.cache_resource(show_spinner=False)
def get_pipeline():
    return RagPipeline(settings)


@st.cache_data(show_spinner=False)
def get_facets():
    return QdrantStore(settings).facets()


@st.cache_data(show_spinner=False)
def get_report() -> dict:
    path = settings.root / "data" / "index_report.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# ----------------------------------------------------------------- sidebar
with st.sidebar:
    st.subheader("System")
    cfg = settings.describe()
    st.caption(
        f"**vector db** {cfg['vector_db']}  \n"
        f"**collection** {cfg['collection']}  \n"
        f"**embeddings** {cfg['embeddings']}  \n"
        f"**llm** {cfg['llm']}"
    )
    report = get_report()
    if report:
        c1, c2 = st.columns(2)
        c1.metric("chunks", report.get("chunks", "-"))
        c2.metric("documents", len(report.get("documents", [])))
        st.caption(
            "languages: "
            + ", ".join(f"{k} {v}" for k, v in (report.get("by_language") or {}).items())
        )

    if settings.embeddings_provider == "hashing":
        st.warning(
            "Offline embedder: lexical feature hashing, not a semantic model. "
            "Set EMBEDDINGS_PROVIDER=openai or dial in .env for real retrieval quality.",
            icon=":material/warning:",
        )
    if settings.llm_provider == "offline":
        st.warning(
            "No LLM configured: answers are extractive passages, not generated text.",
            icon=":material/warning:",
        )

    st.divider()
    st.subheader("Retrieval")
    top_k = st.slider("chunks in context (top_k)", 1, 15, settings.top_k)
    hybrid = st.toggle(
        "hybrid search (dense + BM25, RRF)",
        value=settings.hybrid,
        help="Off = dense vectors only. The lexical arm matters most for Kazakh queries.",
    )
    facets = get_facets()
    course = st.selectbox("course filter", ["(all)"] + facets.get("course_code", []))
    section = st.selectbox("section type filter", ["(all)"] + facets.get("section_type", []))
    language = st.selectbox("language filter", ["(all)"] + facets.get("language", []))

    st.divider()
    st.subheader("Demonstrations")
    compare_no_rag = st.toggle(
        "compare against no-RAG", value=False,
        help="Same model, same question, empty context. Shows what retrieval contributes.",
    )
    fence = st.toggle(
        "fence retrieved context", value=settings.fence_context,
        help="Off = feed retrieved text raw. PLS 120 contains a prompt written for an LLM; "
             "with fencing off the model may start obeying it.",
    )
    if not fence:
        st.error("Context fencing is OFF - prompt-injection defence disabled.", icon=":material/error:")

    if st.button("clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# -------------------------------------------------------------------- main
st.title("Syllabus RAG")
st.caption(
    "Retrieval-augmented question answering over four Nazarbayev University "
    "Fall 2026 syllabuses (CSCI 408, PHYS 421, PLS 120, KAZ 378) and two derived "
    "reference notes. Ask in English or Kazakh."
)

if "messages" not in st.session_state:
    st.session_state.messages = []

with st.expander("example questions", expanded=not st.session_state.messages):
    cols = st.columns(2)
    for i, ex in enumerate(EXAMPLES):
        if cols[i % 2].button(ex, key=f"ex{i}", use_container_width=True):
            st.session_state.pending = ex
            st.rerun()


def render_sources(answer) -> None:
    if not answer.sources:
        return
    with st.expander(f"context window: {len(answer.sources)} chunks", expanded=False):
        for i, ch in enumerate(answer.sources, start=1):
            p = ch.payload
            flags = []
            if p.get("contains_llm_prompt"):
                flags.append(":red[contains text addressed to an AI model]")
            if p.get("authority") != "canonical":
                flags.append(f"authority: {p.get('authority')}")
            if len(ch.matched_languages) > 1:
                flags.append("matched in " + "/".join(ch.matched_languages))
            st.markdown(
                f"**[S{i}]** `{p.get('doc_id')}` - {p.get('course_code') or 'cross-course'} - "
                f"*{p.get('section_heading')}*  \n"
                f"score **{ch.score:.4f}** | type `{p.get('section_type')}` | "
                f"lang `{p.get('language')}` | {p.get('word_count')} words"
                + ("  \n" + " · ".join(flags) if flags else "")
            )
            st.text(ch.text if len(ch.text) < 1500 else ch.text[:1500] + " ...")
            st.divider()


def render_meta(answer) -> None:
    bits = [
        f"retrieval {answer.retrieval_ms:.0f} ms",
        f"generation {answer.generation_ms:.0f} ms",
        f"context {answer.context_chars} chars",
        f"model {answer.model}",
    ]
    if answer.filters_used:
        bits.append(f"filters {answer.filters_used}")
    if answer.confidence:
        bits.append(f"top cosine {answer.confidence:.3f}")
    if not answer.fenced:
        bits.append(":red[unfenced]")
    st.caption(" | ".join(bits))


for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("answer") is not None:
            render_sources(msg["answer"])
            render_meta(msg["answer"])

prompt = st.chat_input("Ask about your courses...") or st.session_state.pop("pending", None)

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    filters = {}
    if course != "(all)":
        filters["course_code"] = course
    if section != "(all)":
        filters["section_type"] = section
    if language != "(all)":
        filters["language"] = language

    pipe = get_pipeline()
    with st.chat_message("assistant"):
        try:
            if compare_no_rag:
                left, right = st.columns(2)
                with left:
                    st.markdown("##### with retrieval")
                    with st.spinner("retrieving and generating..."):
                        ans = pipe.answer(prompt, filters=filters or None, top_k=top_k,
                                          hybrid=hybrid, fence=fence)
                    st.markdown(ans.answer)
                    render_sources(ans)
                    render_meta(ans)
                with right:
                    st.markdown("##### without retrieval")
                    with st.spinner("generating..."):
                        bare = pipe.answer_without_retrieval(prompt)
                    st.markdown(bare.answer)
                    st.caption(f"generation {bare.generation_ms:.0f} ms | no context supplied")
            else:
                with st.spinner("retrieving and generating..."):
                    ans = pipe.answer(prompt, filters=filters or None, top_k=top_k,
                                      hybrid=hybrid, fence=fence)
                st.markdown(ans.answer)
                render_sources(ans)
                render_meta(ans)
        except Exception as exc:  # provider errors: quota, timeout, outage
            st.error(f"The model provider returned an error, so no answer was produced.\n\n{exc}",
                     icon=":material/error:")
            st.stop()

    st.session_state.messages.append(
        {"role": "assistant", "content": ans.answer, "answer": ans}
    )
