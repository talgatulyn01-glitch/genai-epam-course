# Requirement-to-artifact map

One row per numbered step of the assignment: the artifact in this repository,
the commit that introduced it, and the command that demonstrates it.

| # | Requirement | Artifacts | Verify with |
|---|---|---|---|
| 1 | Project description `.md` — idea, concepts, design, dataset concept, technical details, requirements, limitations | [`PROJECT.md`](../PROJECT.md) (§1-§9), [`README.md`](../README.md) | read it; §7 carries the measured numbers and §9 the limitations |
| 2 | Source data files prepared, representative and well annotated | [`data/source/`](../data/source) (4 originals, untouched), [`data/annotations/`](../data/annotations) (metadata + 80 section markers + 32 fact assertions), [`data/authored/`](../data/authored) (Kazakh→English translation, 2 derived notes), [`data/raw/`](../data/raw) (generated dataset, 106 sections / 146 chunks), `scripts/convert_sources.py`, `scripts/verify_dataset.py` | `python -m scripts.convert_sources` then `python -m scripts.verify_dataset` → *729 body lines + 32 facts checked* |
| 3 | Local database with storage and vector search | [`docker-compose.yml`](../docker-compose.yml) (Qdrant, ports 6333/6334, named volume), `syllabus_rag/vectordb.py` (collection with a dense cosine vector **and** a BM25 sparse vector with IDF modifier, payload + full-text indexes) | `docker compose up -d && curl localhost:6333/healthz`; dashboard at `localhost:6333/dashboard`; `QDRANT_MODE=local` runs embedded for offline grading |
| 4 | Embeddings client, any model, reasonable vector size | `syllabus_rag/embeddings.py` — the demo runs OpenAI `text-embedding-3-small` at 1536-d; the evaluation used Google `gemini-embedding-001` at 1536-d (Matryoshka-shortened from 3072) via its OpenAI-compatible endpoint. The same client also drives EPAM DIAL and Ollama `bge-m3`, plus a deterministic offline lexical embedder. Batching, rate-limit pacing (`EMBEDDING_RPM`), retries that honour the server's retry-after hint, and fail-fast on a daily quota | `python -m syllabus_rag.cli stats` prints the active embedder and dimension |
| 5 | Fill the DB via script automation | `syllabus_rag/ingest.py`, `syllabus_rag/cli.py` (`ingest` subcommand); writes [`data/index_report.json`](../data/index_report.json) with per-course, per-language, per-section-type counts and timings | `python -m syllabus_rag.cli ingest --recreate` → *146 points upserted* |
| 6 | LLM client to DIAL or another provider, simple request/response | `syllabus_rag/llm.py` — the demo runs OpenAI `gpt-4o-mini`; the evaluation used Google `gemini-3.5-flash-lite`. One OpenAI-compatible client drives OpenAI, Gemini, DIAL (via `{base}/openai/deployments/{model}`) and OpenAI, with a request timeout, plus an offline extractive fallback | `python -m syllabus_rag.cli ask "..."`; the footer line prints the active model |
| 7 | UI of any kind, input in and results out | `syllabus_rag/app.py` (Streamlit: chat, filters, per-chunk score/language/flag panel, latency split, no-RAG and fencing toggles), `syllabus_rag/cli.py` (`ask`, `search`, `eval`, `stats`) | `streamlit run syllabus_rag/app.py` |
| 8 | Joined RAG system: UI → query embedding → vector search → LLM with retrieved documents in one context window → answer | `syllabus_rag/rag.py` (fenced context assembly, grounded system prompt, citations), `syllabus_rag/retrieval.py` (hybrid fan-out, RRF, translation dedupe, diversity cap + backfill, confidence probe) | `python -m syllabus_rag.cli ask "Which of my courses let me use ChatGPT?"` → per-course answer with `[S#]` citations; [`docs/DEMO.md`](DEMO.md) has captured output |
| 9 | 1-3 minute video showing each component, link in the `.md` | link at the top of [`PROJECT.md`](../PROJECT.md); timed shot list in [`docs/VIDEO.md`](VIDEO.md) | **outstanding — record and paste the link** |

## Beyond the formal requirements

Evidence for the quality, originality and implementation part of the mark.

| What | Where |
|---|---|
| Gold-standard evaluation: 35 annotated questions, hit@k / recall@k / strict@k / MRR / section@k, hybrid-vs-dense ablation run with both Gemini and the offline embedder, saved result JSONs | `data/eval/questions.jsonl`, `eval/evaluate.py`, `eval/results/`, PROJECT.md §7 |
| Bilingual corpus with translation-augmented indexing: Kazakh original and English translation share a `source_chunk_id`, so either can match but a passage takes one context slot | `syllabus_rag/chunking.py`, `syllabus_rag/retrieval.py` |
| Kazakh morphological stemming on the lexical arm, motivated by published Kazakh retrieval benchmarks | `syllabus_rag/textutil.py`, PROJECT.md §9 and Appendix B |
| Dataset provenance proof: every line traced to the source document, every cross-language figure asserted | `scripts/verify_dataset.py`, `data/annotations/facts.yaml` |
| Indirect prompt injection found in the real corpus (3 pages of LLM instructions inside the PLS 120 syllabus), defended with per-request nonce fencing, declared-data prompting and ingestion-time flagging, and demonstrated before/after | `scripts/injection_demo.py`, `syllabus_rag/rag.py`, PROJECT.md §6 |
| A measured negative result, reported rather than hidden: the similarity-threshold refusal gate does not separate in-scope from out-of-scope on this corpus, so it ships disabled with the measurements that justify that | PROJECT.md §7, `syllabus_rag/config.py` |
| Conflicting and erroneous source data preserved on purpose, with eval questions targeting it | PROJECT.md §4.4, questions `q28` and `q30` |
| 35 unit and integration tests | `tests/`, `python -m pytest` |
| Runs with zero credentials for reproducible grading | `README.md`, `EMBEDDINGS_PROVIDER=hashing` + `LLM_PROVIDER=offline` + `QDRANT_MODE=local` |
