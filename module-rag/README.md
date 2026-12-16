# Syllabus RAG

Retrieval-augmented question answering over four real Nazarbayev University
Fall 2026 syllabuses (CSCI 408, PHYS 421, PLS 120, KAZ 378) plus two derived
reference notes. Bilingual: KAZ 378 is in Kazakh and is indexed both in the
original and in English translation.

- **[PROJECT.md](PROJECT.md)** — full write-up: idea, design, dataset, measurements, limitations
- **[REPORT.md](REPORT.md)** — Advanced-RAG study: metrics, automated evaluation, enhancements and results
- **[docs/GRADING.md](docs/GRADING.md)** — each assignment requirement mapped to its artifact and the command that proves it

## Quick start

```bash
pip install -r requirements.txt
cp .env.example .env            # then fill in a provider: OPENAI_API_KEY alone is
                                # enough (the demo uses OpenAI); the Gemini free-tier
                                # block in .env.example was used for the evaluation

docker compose up -d            # Qdrant on :6333 (Docker Desktop on Windows)
curl localhost:6333/healthz

python -m scripts.verify_dataset    # proves the committed dataset matches the sources
python -m syllabus_rag.cli ingest --recreate   # ~15 s on OpenAI, ~2 min on Gemini free tier

streamlit run syllabus_rag/app.py                              # web UI
python -m syllabus_rag.cli ask "Which courses let me use AI?"   # CLI
```

`data/raw/` is committed, so `convert_sources` is only needed to regenerate it
from the PDFs, and it needs poppler's `pdftotext` (see PROJECT.md §8).

### No API key? It still runs

```bash
QDRANT_MODE=local EMBEDDINGS_PROVIDER=hashing EMBEDDING_DIM=512 \
LLM_PROVIDER=offline python -m syllabus_rag.cli ingest --recreate
```

Embedded Qdrant on disk, a deterministic lexical embedder, and extractive
answers instead of generated ones. Enough to exercise and evaluate the whole
pipeline offline; not a substitute for a semantic model.

### Fully local, open-source, no API key

The clients are OpenAI-compatible, so Ollama needs no code change:

```bash
ollama pull bge-m3 && ollama pull qwen2.5:7b
```

```ini
EMBEDDINGS_PROVIDER=openai
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_API_KEY=ollama
EMBEDDING_MODEL=bge-m3
EMBEDDING_DIM=1024
LLM_PROVIDER=openai
LLM_MODEL=qwen2.5:7b
```

`bge-m3` is multilingual and is the better embedder for the Kazakh half of this
corpus. Re-run `ingest --recreate` after changing the model: the collection is
created at a fixed vector size.

## Commands

`make` shortcuts (on Windows without `make`, run the `python -m ...` commands
from the quick start directly):

| command | what it does |
|---|---|
| `make up` / `make down` | start / stop the Qdrant container |
| `make convert` | rebuild `data/raw/*.md` from the original PDFs and DOCX |
| `make verify` | check the dataset still matches the source documents |
| `make ingest` | chunk, embed, upsert (writes `data/index_report.json`) |
| `make ui` | Streamlit interface |
| `make ask Q="..."` | one question from the CLI |
| `make eval` | retrieval metrics against the 35-question gold set |
| `python evaluation/run_eval.py --config baseline` | evidence-level + LLM-judged evaluation under several operating conditions (see [REPORT.md](REPORT.md)) |
| `python evaluation/compare.py baseline <config>` | side-by-side comparison of two evaluation runs |
| `make injection-demo` | prompt-injection before/after comparison |
| `make reset` | drop the local index and generated markdown |
| `make test` | run the test suite (35 tests) |

`cli ask` flags worth knowing: `--no-rag` (same model, no context), `--unfenced`
(disable injection defence), `--dense-only`, `--course CSCI\ 408`, `--top-k N`.

## Layout

```
data/source/        the four original syllabuses, untouched
data/annotations/   per-document metadata + section markers + fact assertions
data/authored/      Kazakh->English translation, two derived reference notes
data/raw/           generated annotated markdown (the dataset proper)
data/eval/          35 gold questions
syllabus_rag/       config, chunking, embeddings, vectordb, retrieval, llm, rag, cli, app
scripts/            convert_sources, verify_dataset, injection_demo, init_git
eval/               evaluate.py + saved results
tests/              35 unit and integration tests
docs/               GRADING.md (requirement-to-artifact map)
```
