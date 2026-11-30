# Demonstration video — shot list

Target 2:45–3:00. Requirement 9 asks that **each component from steps 1–8 is
visible** with spoken commentary, plus one end-to-end run. Record in one take if
you can; the prep below means nothing has to load on camera.

## Before you hit record

In PowerShell, with the venv activated and Docker Desktop running:

```powershell
docker compose up -d                       # Qdrant; the index persists in .qdrant_storage
python -m syllabus_rag.cli stats           # expect 146 points, text-embedding-3-small (dim=1536)
streamlit run syllabus_rag/app.py          # leave it running in a browser tab
```

**Don't re-ingest.** The index is already in Qdrant and survives restarts. On
the Gemini free tier, an ingest takes about two minutes and uses 146 of the
1,000 embedding requests allowed per day. Every question uses one more.
Rehearse the three queries once, then record. If the UI shows "quota
exhausted", the daily limit resets at midnight Pacific time.

Open these and nothing else:

1. Editor with `PROJECT.md` and the `syllabus_rag/` tree visible
2. Terminal, font size up, window wide
3. `localhost:6333/dashboard` → the `syllabus_kb` collection
4. The Streamlit tab
5. `data/raw/KAZ378.md` in a tab (Kazakh text on screen looks good)

Keep hands off the mouse while talking. Say numbers out loud — they are what
makes it sound measured rather than demoed.

---

## 0:00–0:20 — Idea (requirement 1)

**On screen:** the four PDFs/DOCX in `data/source/`, then `PROJECT.md`.

> "Four real syllabuses from my own semester — computer science, physics,
> political theory, and Kazakh cinema. They're in different templates, one is
> entirely in Kazakh, and their rules contradict each other. One course requires
> ChatGPT for a weekly assignment, another treats unreferenced AI use as
> misconduct. Answering 'can I use AI in this course' means reading four
> documents in two languages, so that's what I built."

## 0:20–0:50 — Dataset (requirement 2)

**On screen:** `data/annotations/KAZ378.yaml`, then `data/raw/KAZ378.md`, then run:

```powershell
python -m scripts.verify_dataset
```

Show `scripts/convert_sources.py` in the editor, but **don't run it on this
machine**. The `pdftotext` installed here comes from MiKTeX, not poppler. It
extracts the PDFs slightly differently, so running the converter would change
`data/raw` and the dataset would no longer match the index. The committed
dataset was generated with poppler and verifies cleanly.

> "The originals are never edited. Each gets a sidecar with metadata and regex
> section markers, and a converter turns PDF and DOCX into annotated markdown —
> 7 documents, 106 sections, 146 chunks, two languages. Because the dataset is
> generated, I can verify it: 729 body lines must appear verbatim in the source
> extraction, and 32 facts carried across the Kazakh-English boundary are checked
> string by string. A mistranslated deadline fails the build."

## 0:50–1:10 — Database (requirement 3)

**On screen:** `docker-compose.yml`, then `docker compose ps`, then the Qdrant dashboard.

> "Qdrant locally in Docker. One collection, two vectors per point: a dense
> embedding for cosine search, and a BM25 sparse vector with Qdrant's IDF
> modifier. Hybrid search and rank fusion happen inside the database."

## 1:10–1:30 — Embeddings + ingestion (requirements 4 and 5)

**On screen:** `syllabus_rag/embeddings.py`, then `syllabus_rag/ingest.py`, then
`data/index_report.json`, then run:

```powershell
python -m syllabus_rag.cli stats
```

Don't run `ingest` on camera. It takes about two minutes on the free tier.
`stats` and the report file show its result instantly.

> "The embeddings client is provider-agnostic. This demo runs OpenAI
> text-embedding-3-small at 1536 dimensions; I evaluated with Google's
> gemini-embedding-001 through the same code, and it also runs DIAL or an
> offline fallback. Only the config changes. The ingest script chunks on
> section boundaries and puts a provenance header on every chunk, so 'final exam
> 20 percent' isn't ambiguous across four similar syllabuses. Then it embeds
> and upserts: 146 chunks."

## 1:30–1:45 — LLM client (requirement 6)

**On screen:** `syllabus_rag/llm.py`.

> "The LLM client is OpenAI-compatible too, so OpenAI, Gemini and DIAL all go
> through one class; only the base URL and the key change. Here it's GPT-4o
> mini at temperature 0.1, with a timeout and retries that respect the
> provider's rate limits."

## 1:45–2:35 — The system working (requirements 7 and 8)

**On screen:** Streamlit. Run these three, in this order.

**Query 1 — cross-course, the flagship.** Click the example
*"Which of my courses let me use ChatGPT, and under what conditions?"*

> "This needs three documents at once. It answers per course and cites each
> one — and here in the context panel you can see which chunks were retrieved,
> their scores, and that two different courses are represented."

**Query 2 — cross-lingual.** Type
*"How many classes can I miss in Kazakh cinema before I fail?"*

> "The question is English, the answer lives in a Kazakh document. I index the
> Kazakh original and an English translation sharing one source id, so either
> can match but a passage only takes one slot in the context window. Three
> unexcused absences — and it cites the Kazakh syllabus."

**Query 3 — refusal.** Type *"What is the weather in Astana tomorrow?"*

> "And it declines instead of inventing, because the prompt forbids anything
> outside the retrieved context."

If you have time, flip the **compare against no-RAG** toggle on query 1 and show
the two columns side by side — that is the clearest 10 seconds in the whole
video.

## 2:35–2:55 — The thing nobody else will have

**On screen:** `data/raw/PLS120.md` scrolled to the LLM prompt section, then:

```bash
python -m scripts.injection_demo
```

> "One last thing. My political theory syllabus contains three pages written as
> instructions to a language model — the debate assignment prompt, with ALL-CAPS
> commands and output templates. That's a quarter of my biggest document, and it
> gets retrieved. Unfenced, the model starts obeying it. So every retrieved
> passage is wrapped in a random per-request delimiter and declared as data, and
> the ten chunks that carry that text are flagged at ingestion. Real prompt
> injection, out of my own coursework."

## 2:55–3:00 — Close

> "Measured on 35 gold questions, with Gemini embeddings: the right document is
> in the top eight every time, MRR is 0.96, and on multi-document questions
> hybrid search finds all the needed courses where dense-only finds two out of
> three. Numbers, dataset and limitations are all in PROJECT.md."

---

## Don't

- Don't run `pip install` or `docker compose up` on camera.
- Don't read the system prompt aloud; show it for two seconds.
- Don't claim the system is multilingual *in general* — it handles these two
  languages, on this corpus.
- Don't run `ingest` or `eval` on camera. Both are slow on the free tier and
  use up the daily embedding quota.
- Don't overstate the hybrid result. "All three multi-document questions" is
  accurate; "hybrid is always better" is not.

## After recording

Upload the video as unlisted (YouTube) or share it by link (Google Drive), then
paste the link into the table at the top of `PROJECT.md`, replacing
`TODO: paste link here`. Commit and push.
