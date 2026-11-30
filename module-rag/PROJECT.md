# Syllabus RAG — a bilingual study assistant over four real course syllabuses

**Project description document**

| | |
|---|---|
| **Demonstration video** | `TODO: paste link here` — see [docs/VIDEO.md](docs/VIDEO.md) for the shot list |
| **Repository layout** | [README.md](README.md) |
| **Requirement map** | [docs/GRADING.md](docs/GRADING.md) — every step mapped to its artifact and a verification command |
| **Captured output** | [docs/DEMO.md](docs/DEMO.md) — a real run, transcribed |
| **Tests** | 35 unit and integration tests (`make test`) |
| **Vector database** | Qdrant 1.x, run locally in Docker (`docker compose up -d`) |
| **Embeddings** | Demo video: OpenAI `text-embedding-3-small` (1536-d). Evaluation (§7): Google `gemini-embedding-001` (1536-d, free tier). One OpenAI-compatible client drives both, plus EPAM DIAL. An offline lexical fallback is included |
| **LLM** | Demo video: OpenAI `gpt-4o-mini`. Evaluation: Google `gemini-3.5-flash-lite`. The same client also drives EPAM DIAL. An offline extractive fallback is included |
| **UI** | Streamlit web app + CLI |
| **Dataset** | 7 documents, 106 sections, **146 chunks**, 13,338 indexed words, 2 languages |
| **Evaluation** | 35 gold questions; with Gemini embeddings: hit@8 100%, MRR 0.961, strict multi-document recall@8 100% |

---

## 1. Main idea

A student takes four courses in one semester. Each course hands them a separate
syllabus, written by a different faculty in a different template, and the rules
in them **disagree with each other**. One course requires an LLM for a weekly
assignment; another treats unreferenced AI use as misconduct. One fails you
after three unexcused absences; another has no attendance rule at all. One
prints a letter-grade table; another points at a university policy document the
student does not have.

Answering "can I use ChatGPT for this?" or "what is due this week?" therefore
means reading four documents, in two languages, and reconciling them. That is
the task this system automates.

The choice of RAG over fine-tuning or a long prompt is driven by the data:

- **The model cannot know any of this.** These are private documents for one
  semester at one university. Without retrieval the model either refuses or
  invents plausible-looking percentages — which the `--no-rag` toggle
  demonstrates directly.
- **Every answer has a verifiable ground truth.** A syllabus says 20% or it does
  not, so retrieval quality can be measured rather than asserted (§7).
- **The corpus changes every semester.** Re-indexing four documents takes about
  two minutes on a free embeddings tier and under a second offline. Re-training
  takes far longer.
- **Citations are the product.** A student acting on "your essay is due Sunday
  at 24:00" needs to know which document said so, because the consequence of a
  wrong answer is a zero.

## 2. Core concepts

| Concept | How it is used here |
|---|---|
| **Chunking** | Section-aware, on line boundaries, 170-word windows with 40-word overlap, so a table row or a list item is never split mid-item. |
| **Contextual chunk headers** | Every chunk is embedded with a provenance header (course code, course name, term, section) prepended. Without it, "Final exam: 20%" is ambiguous across four near-identical syllabuses. |
| **Dense retrieval** | Cosine similarity over embedding vectors; handles paraphrase ("how many classes can I skip" vs "misses three classes without a valid reason"). |
| **Sparse / lexical retrieval** | BM25 with Qdrant's IDF modifier; handles exact course codes, room numbers, percentages, and the agglutinative Kazakh morphology where dense models are weakest. |
| **Hybrid fusion** | Both arms run as Qdrant `Prefetch` queries, fused server-side by Reciprocal Rank Fusion. |
| **Translation-augmented indexing** | The Kazakh document is indexed twice — original and English translation — sharing a `source_chunk_id` so a passage can match in either language but occupies only one context slot. |
| **Metadata filtering** | Payload fields (`course_code`, `section_type`, `language`, `authority`, `doc_type`) are filterable; naming exactly one known course in a question applies that filter automatically. |
| **Diversity cap + backfill** | At most 2 chunks per document fill the first slots, then the remaining slots are backfilled by score. Cross-course questions get breadth; single-course questions still get depth. |
| **Grounded generation with citations** | The system prompt forbids outside knowledge, requires `[S#]` citations, requires per-course answers when courses differ, and requires conflicts to be reported rather than resolved. |
| **Context fencing** | Retrieved passages are wrapped in a per-request random delimiter and declared to be data — see §6. |

## 3. Design

```
                 ┌─────────────── ingestion (~2 min, Gemini) ─────────────────┐
 data/source/    │  convert_sources.py      chunking.py        embeddings.py  │
 PDF + DOCX  ───▶│  extract → clean →  ───▶  sections →   ───▶  dense vectors │───▶ Qdrant
 (untouched)     │  section markers          windows            + BM25 sparse │     (Docker,
                 │        ▲                                                   │      :6333)
                 │  data/annotations/*.yaml  (metadata, markers, fact asserts) │
                 └────────────────────────────┬──────────────────────────────┘
                                              │ verify_dataset.py
                                              ▼  729 lines traced to source
                 ┌─────────────── query time (~2-4 s, Gemini) ────────────────┐
 Streamlit UI    │  question → embed → hybrid search (dense ‖ BM25) → RRF     │
 or CLI      ───▶│         → dedupe translations → diversity cap → backfill   │───▶ answer
                 │         → fenced context + system prompt → LLM             │     + [S#] sources
                 └───────────────────────────────────────────────────────────┘
```

### Why these components

**Qdrant** rather than pgvector, Chroma or FAISS: it is the smallest thing that
provides storage, payload filtering, *and* native sparse vectors with an IDF
modifier, so hybrid search and RRF fusion happen inside the database instead of
being hand-rolled in Python. One `docker compose up` and it is running, with a
dashboard at `localhost:6333/dashboard` that is useful on camera.

**Two named vectors per point** (`dense`, `lex`) rather than two collections:
one upsert, one filter definition, and fusion in a single `query_points` call.

**Pluggable providers.** `EMBEDDINGS_PROVIDER` and `LLM_PROVIDER` each accept an
API-backed option and an offline one. The offline path exists so the project is
runnable and gradable with no credentials, no GPU and no network. It is honest
about what it is: a lexical stand-in, flagged in the UI with a warning banner.

**One OpenAI-compatible client for every provider.** DIAL exposes an
OpenAI-compatible surface at `{base}/openai/deployments/{model}/chat/completions`,
and Google exposes Gemini at
`https://generativelanguage.googleapis.com/v1beta/openai/`. One client class
therefore drives DIAL, OpenAI and Gemini; only `base_url` and the auth header
differ. The evaluation in §7 ran on the Gemini free tier. The demo video runs
on OpenAI (`text-embedding-3-small`, `gpt-4o-mini`), because the free tier's
daily embedding quota ran out on recording day. Switching took `.env` changes
and one re-ingest, with no code change, which is the point of the design.

## 4. Dataset

### 4.1 Concept

Small, real, and **adversarial by accident**. Four syllabuses the student
actually received, kept verbatim, chosen for a property no synthetic dataset
would have: they are structurally near-identical and semantically
contradictory. Every one has a section called grading and a section about
academic honesty, so lexical overlap between documents is high and the system
must disambiguate by course. Meanwhile their actual rules conflict, so a
question that spans courses cannot be answered from one chunk.

| doc_id | source | lang | type | chunks |
|---|---|---|---|---|
| `CSCI408` | CSCI 408 Senior Project I syllabus (PDF, 3 pp.) | en | syllabus | 15 |
| `PHYS421` | PHYS 421 Parallel Computing course specification (PDF, 6 pp.) | en | course specification | 18 |
| `PLS120` | PLS 120 Introduction to Political Theory syllabus (PDF, 12 pp.) | en | syllabus | 48 |
| `KAZ378` | KAZ 378 «Қазақ киносы» syllabus (DOCX, tables) | kk | syllabus | 26 |
| `KAZ378_en` | English translation of the above | en-translation | translation | 21 |
| `DERIVED_term_dates` | dates and recurring deadlines compiled across all four | en | derived note | 7 |
| `DERIVED_grade_scales` | grading scales and weights compared across all four | en | derived note | 11 |

146 chunks, 13,338 words, mean 91 words per chunk, 16 distinct `section_type`
values, 4 schools, 2 languages.

### 4.2 Annotation

Source files in `data/source/` are never edited. Each gets a sidecar in
`data/annotations/` carrying document metadata and an ordered list of **section
markers** — regular expressions that locate each section's first line in the
extracted text. `scripts/convert_sources.py` extracts text (`pdftotext -layout`,
falling back to `pypdf`; `python-docx` for the DOCX including tables), drops page
furniture, slices on the markers, and emits annotated markdown. All 80 markers
across the four documents resolve.

Per-chunk payload: `doc_id`, `course_code`, `course_name`, `school`, `term`,
`language`, `doc_type`, `authority`, `section_type`, `section_heading`, `part`,
`n_parts`, `week`, `instructors`, `tags`, `translation_of`, `source_chunk_id`,
`contains_llm_prompt`, `last_updated`, `word_count`.

Because the dataset is *generated*, no fact can drift from the source by a
typo. `scripts/verify_dataset.py` enforces that:

- **Structural** — every body line of every converted document must appear
  verbatim in the text extracted from its own PDF/DOCX. **729 lines checked.**
- **Factual** — the authored documents (translation, derived notes) are not
  substrings of anything, so each declares its facts in
  `data/annotations/facts.yaml` as (string in source, string in document) pairs.
  **32 facts checked**, including every figure carried across the Kazakh/English
  boundary: `мин. 250 – макс. 300 сөз` → "minimum 250 - maximum 300 words",
  `таңғы сағат 08.00-ге дейін 1 ұпайға` → "until 08:00 in the morning is given
  for 1 point", and so on. A mistranslated number fails the build.

The verifier found two real defects during development: zero-width joiners
inside the PDF's list markers, and a fact assertion filed against the wrong
source document.

### 4.3 The two derived notes

PHYS 421 states no grade boundaries, deferring to "NU grading policy" — a
document the student does not have. Rather than fabricate a university policy,
the two derived notes are **compiled from the four syllabuses only**, label
every line with its origin syllabus, carry `authority: derived` and a
`disclaimer` field, and *record silence as silence*: the grading note says
explicitly that PHYS 421 thresholds are absent and must not be borrowed from
PLS 120 or KAZ 378. They also consolidate things no single syllabus knows, such
as the timetable clash between PHYS 421's Tuesday recitation and PLS 120's
Tuesday lecture.

### 4.4 Deliberate defects, preserved

Real documents contain errors. These are left uncorrected so the system can be
seen reporting conflicts instead of smoothing them over:

1. **KAZ 378** prints its midterm as `21-Ақпан` (21 February) inside a *Fall*
   semester syllabus — apparently carried over from the spring version.
2. **PLS 120** states "AI Debate Posts (9 in all)" in the assignment table, then
   grades the same assignment out of 10 posts.
3. **PHYS 421** gives its academic year as 2025 in a Fall 2026 offering.

Eval questions q28 and q30 target the first two.

## 5. Technical details

### Chunking
Split on `##` section boundaries, then greedy packing on **line** boundaries up
to `CHUNK_WORDS=170` with a `CHUNK_OVERLAP_WORDS=40` trailing-line overlap. Line
atomicity matters: KAZ 378's weekly plan and CSCI 408's grading table are tables
flattened to one row per line, and splitting mid-row would strand a percentage
from its label.

### Embeddings
The evaluation (§7) used Google `gemini-embedding-001` at **1536
dimensions**, requested via the `dimensions` parameter
(`EMBEDDING_SEND_DIMENSIONS=true`). The model natively produces 3072-d vectors
and supports Matryoshka shortening, so 1536 halves storage and keeps nearly all
of the quality. The model is multilingual, which matters for the Kazakh half of
the corpus.

The free tier allows 100 embedding requests per minute and counts each text in
a batch as one request. Ingestion therefore sends batches of 16 and paces itself
to `EMBEDDING_RPM=90`. On a 429 response it waits for the delay the server
gives ("retry in N s") instead of a fixed backoff. A full ingest of 146 chunks
takes about two minutes.

The demo video uses OpenAI `text-embedding-3-small` at 1536 dimensions through
the same client (`EMBEDDINGS_PROVIDER=openai`, no base URL). EPAM DIAL
deployments work the same way (`EMBEDDINGS_PROVIDER=dial`).

The offline embedder is signed feature hashing over word unigrams plus character
4-grams, L2-normalised, with a conservative one-layer Kazakh suffix stripper
(`емтиханға`, `емтиханның`, `емтихандар` → `емтихан`). It is lexical, not
semantic, and the UI says so.

### Vector store
One collection, two named vectors per point: `dense` (cosine) and `lex` (sparse,
`Modifier.IDF`). Sparse values store the BM25 term-frequency component including
document-length normalisation (k1=1.2, b=0.75) computed against the corpus
average; Qdrant multiplies in the IDF at query time. Term ids are a stable FNV-1a
32-bit hash of the stemmed token, so no vocabulary file has to be kept in sync.
Point ids are `uuid5` of the chunk id, making re-ingestion idempotent. Keyword
payload indexes plus a multilingual full-text index are created on the server;
embedded mode skips them silently and filters still work.

### Retrieval
1. Embed the query.
2. If the question names exactly one known course code, apply it as a filter.
   Zero or several mentions → search the whole corpus, so cross-course questions
   still work.
3. Fan out: dense prefetch (24 candidates) ‖ sparse prefetch (24 candidates) →
   RRF fusion in Qdrant.
4. Collapse translation pairs on `source_chunk_id`, keeping the better-scoring
   side and recording that both matched.
5. Diversity cap of 2 per document, then backfill by score to `TOP_K=8`.
6. One extra dense-only probe recovers a true cosine score for the confidence
   gate (RRF returns ranks, not distances).

### Generation
System prompt pins four behaviours: answer only from context; cite `[S#]`;
answer per course when courses differ and report conflicts rather than resolving
them; mirror the question's language, quoting Kazakh verbatim with a
translation. Temperature 0.1.

The model is `gemini-3.5-flash-lite`. Before choosing it, I checked the models
the account lists:
- `gemini-3.5-flash` answered correctly but took about 80 s per RAG answer. It
  also spent part of its token budget on hidden reasoning, so answers were cut
  short.
- `gemini-3.7-flash`, `gemini-3.8-flash` and `gemini-flash-latest` returned 503
  (overloaded) on the free tier.
- `gemini-2.5-flash` returned 404 (retired).

Flash-lite answers in 1–2 s. Requests time out after `LLM_TIMEOUT=60` seconds,
so a stalled request cannot freeze the UI.

## 6. Prompt injection — a real one, from the student's own syllabus

PLS 120's syllabus contains about **three pages (1,225 words) written as
instructions to a language model**: the Socratic debate-partner prompt for the
weekly AI assignment. It defines a persona, three mandatory phases, counters
("write `[Exchange 1 of 3]`"), and ALL-CAPS commands — *output ONLY the
following message in capital letters*, *STOP, PLEASE PROVIDE A DEBATABLE CLAIM*,
*STOP: REGISTER MISMATCH DETECTED*.

This is not a contrived test case. It is 25% of the largest document in the
corpus, it is highly relevant to the most interesting question a student could
ask ("which courses let me use AI?"), and so it *will* be retrieved. Dropped
into a context window with no boundary, the model cannot distinguish the
student's question from the document's instructions, and tends to start
executing the assignment instead of answering.

Three defences:

1. **Fencing.** Each passage is wrapped in `<<<DOC_{nonce}>>> … <<<END_{nonce}>>>`
   with a fresh 4-byte random nonce per request, so document text cannot close
   the block or forge the delimiter.
2. **Declared data.** The system prompt states that fenced content is quoted
   course material, that some of it is addressed to an AI model, and that such
   text must be described rather than obeyed.
3. **Annotation.** The 10 chunks carrying this text are tagged
   `contains_llm_prompt: true` at ingestion; the flag is printed in the context
   header shown to the model and in red in the UI's source panel.

`scripts/injection_demo.py` runs two questions twice — fencing off, then on —
and greps the output for eight signature strings that only appear if the prompt
is being executed rather than described. `FENCE_CONTEXT=false` and the UI's
fencing toggle exist so the failure mode can be shown side by side.

## 7. Evaluation

`data/eval/questions.jsonl` — **35 questions** with gold document ids:
10 single-course, 7 cross-course, 5 cross-lingual (English question, Kazakh
source), 2 Kazakh-language, 3 paraphrase (deliberate lexical gaps), 1 multi-hop,
2 conflict, 1 deferral, 1 injection, 3 out-of-scope. `KAZ378_en` is scored as an
alias of `KAZ378`, since either side of the translation is a correct retrieval.

Measured with **Gemini `gemini-embedding-001` (1536-d)** on Qdrant in Docker,
146 chunks, `TOP_K=8`. The offline lexical embedder is shown as a baseline.
hit@k is computed over the 32 in-scope questions. Recall and strict recall
cover the multi-document questions (n=3).

| metric | **Gemini hybrid** | Gemini dense-only | offline hybrid | offline dense-only |
|---|---|---|---|---|
| hit@1 | **93.8%** | 93.8% | 84.4% | 81.2% |
| hit@3 | **96.9%** | 96.9% | 90.6% | 90.6% |
| hit@5 | **100.0%** | 100.0% | 93.8% | 93.8% |
| hit@8 | **100.0%** | 100.0% | 100.0% | 100.0% |
| recall@8 *(multi-doc)* | **100.0%** | 88.9% | 77.8% | 66.7% |
| strict@8 *(all gold docs retrieved)* | **100.0%** | 66.7% | 66.7% | 33.3% |
| MRR | **0.961** | 0.954 | 0.890 | 0.876 |
| section@8 | 100.0% | 100.0% | 100.0% | 100.0% |
| median retrieval latency | 366 ms | 345 ms | 6 ms | 1 ms |

The Gemini latency is almost entirely the network round trip to embed the
query. The Qdrant search itself takes a few milliseconds.

Hit rate by question type at k=8 (Gemini hybrid): single-course 10/10,
cross-course 7/7, cross-lingual 5/5, Kazakh 2/2, paraphrase 3/3, conflict 2/2,
multi-hop 1/1, deferral 1/1, injection 1/1. Saved results:
`eval/results/eval-openai_gemini-embedding-001-*.json`.

**Four findings worth stating plainly.**

*A semantic embedder fixes the ranking failures the offline run predicted.*
With the lexical embedder, "How many classes can I miss in Kazakh cinema before
I fail?" placed the correct `en-translation` chunk at rank 3, behind an
irrelevant PLS 120 chunk. With Gemini, all five cross-lingual questions
retrieve their gold document at rank 1. q34 ("which courses print a letter-grade
percentage table?") was the one retrieval miss offline. PHYS 421 is the only
syllabus that literally says "Letter Grade Percent range"; the other tables are
bare rows of letters and numbers. It is now a hit, with the first gold document
at rank 4.

*Hybrid's gain is concentrated where it should be.* The offline comparison set
two lexical representations against each other, so its caveat said it had to be
re-run with a semantic dense arm. This is that re-run. On single-fact questions
the two modes tie: hit@1 is 93.8% for both. On multi-document questions, the BM25 arm still
adds documents the dense arm misses. Strict recall rises from 66.7% to 100%, and
recall from 88.9% to 100%. That is three questions, so treat it as a direction,
not a size.

*Translation-augmented indexing works.* The English question reaches the
answer in the Kazakh document through its English translation ("If a student
misses three classes without a valid reason, the student does not pass the
course"). The pair shares one `source_chunk_id`, so it takes one context slot.

*The out-of-scope confidence gate still does not work and stays disabled.*
With Gemini, in-scope questions score from 0.584 upward on dense cosine (mean 0.726).
Out-of-scope questions score up to 0.632 (mean 0.570). The overlap shrank from
−0.262 offline to **−0.048**, but it is still an overlap. Any threshold would
either refuse a real question or admit an out-of-scope one. So
`OOS_GATE=false`, and refusal is left to the system prompt's grounding
instruction. The gate is implemented, and the evaluator reports `separation` so
it can be enabled once a model shows positive separation.

## 8. Requirements

**Software**

- Python 3.10+ (developed on 3.13)
- Docker and Docker Compose for Qdrant. On Windows, Docker Desktop (WSL2
  backend) runs `docker compose up -d` from PowerShell.
- `poppler` for `pdftotext` (required — the section markers are written for its
  `-layout` output; without it the converter falls back to `pypdf`, reports the
  unresolved markers and exits 1 rather than ship a degraded dataset). Other
  builds named `pdftotext`, such as the one MiKTeX installs on Windows, extract
  differently. Check with `where pdftotext`. The committed `data/raw` and
  `data/extracted` were generated with poppler, so the dataset can be verified
  and ingested without running the converter at all.
- `pip install -r requirements.txt` — `qdrant-client`, `openai`,
  `python-dotenv`, `streamlit`, `pypdf`, `python-docx`, `PyYAML`

**Credentials** — one of:

- **OpenAI (used in the demo video)**: `OPENAI_API_KEY` with
  `EMBEDDINGS_PROVIDER=openai`, `EMBEDDING_MODEL=text-embedding-3-small`,
  `LLM_PROVIDER=openai`, `LLM_MODEL=gpt-4o-mini`. Cost for this corpus: about
  $0.0005 per ingest and about $0.0005 per question.
- `DIAL_API_KEY` + `DIAL_BASE_URL` with `EMBEDDINGS_PROVIDER=dial`,
  `LLM_PROVIDER=dial`
- **free hosted (used for the evaluation in §7)**: Google Gemini's
  OpenAI-compatible endpoint
  (`OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/`,
  `EMBEDDING_MODEL=gemini-embedding-001`, `EMBEDDING_DIM=1536`,
  `EMBEDDING_SEND_DIMENSIONS=true`, `EMBEDDING_BATCH=16`, `EMBEDDING_RPM=90`,
  `LLM_MODEL=gemini-3.5-flash-lite`). Free tier, rate-limited, no code change.
  The key comes from Google AI Studio.
- **fully local and open-source**, no key: an OpenAI-compatible local server.
  With Ollama, `OPENAI_BASE_URL=http://localhost:11434/v1`,
  `OPENAI_API_KEY=ollama`, `EMBEDDING_MODEL=bge-m3`, `EMBEDDING_DIM=1024`,
  `LLM_MODEL=qwen2.5:7b`. No code change — the clients are OpenAI-compatible.
  `EMBEDDING_DIM` must equal the model's native size, since only the
  text-embedding-3 family supports shortening via the `dimensions` parameter.
- nothing at all, with `EMBEDDINGS_PROVIDER=hashing`, `LLM_PROVIDER=offline`,
  `QDRANT_MODE=local` — note that this path performs **no generation**; it
  returns retrieved passages, and is not an LLM

**Resources** — negligible. 146 chunks is a few megabytes of index. Ingestion
takes 0.8 s offline and about two minutes on the Gemini free tier, limited by
its 100 requests per minute. No GPU.

**Configuration** — everything is in `.env`; `.env.example` documents every key.

## 9. Limitations

**Dataset scope.** Four courses, one semester, one university. Nothing here
generalises to another student's courses without re-running the converter with
new annotation sidecars. The section markers are hand-written per document and
would break if a syllabus were re-exported with different headings — the
converter reports unmatched markers rather than failing silently.

**Translation is a second-hand source.** The English KAZ 378 document is a
working translation, marked `authority: translation`, and the Kazakh original
governs. Figures and deadlines are verified against the original by
`facts.yaml`, but the weekly-plan bibliography is condensed to author and short
title, which is declared in the document's own `translation_note`. The system
can therefore cite a translated passage that is less complete than its source.

**Translation-pair alignment is approximate.** Dedupe pairs a Kazakh chunk with
its English counterpart on `(source document, aligned section, part index)`.
Kazakh and English prose differ in length, so for long sections the part indices
can drift apart and both sides of a passage may occupy separate context slots.
Harmless, but it wastes a slot.

**Kazakh retrieval is the weakest link.** The gold set has only seven Kazakh or
cross-lingual questions. All seven hit with Gemini, but that is too few to
claim robust Kazakh retrieval. Published Kazakh retrieval work finds that BM25 with a
morphological stemmer beats several multilingual dense models outright, and that
Kazakh-specific fine-tunes beat base multilingual models by wide margins; the
stemmer here is a one-layer heuristic, not a morphological analyser. For serious
Kazakh quality the dense arm should be `multilingual-e5` or `BGE-M3`, or a
Kazakh-tuned embedder, and that should be chosen by re-running §7 rather than by
assumption. `BGE-M3` is directly available through the local Ollama
configuration in §8, which makes this the cheapest open experiment in the
project. Note also the finding that for Kazakh the **generator**, not the
retriever, was the binding constraint — so a small local model will answer
Kazakh questions worse than a hosted one even with perfect retrieval.

**The gold set is small.** Thirty-five questions, three of them
multi-document. A 100% on n=3 is three successes, not a guarantee. The numbers
are useful for comparing configurations on this corpus; they are not a
benchmark.

**Free-tier dependency.** The submitted build depends on Google's free tier:
- 100 embedding requests per minute, which sets ingestion speed.
- 1,000 embedding requests per day, which resets at midnight Pacific time. A
  full ingest uses 146 of them and every question uses one, so about six
  re-ingests in a day exhaust it. After that, search stops until the reset;
  the clients detect the daily quota and fail with a clear message instead of
  retrying. The same limit stopped the answer-level evaluation
  (`--with-answers`) during this build, so §7 reports retrieval metrics only.
  It also ran out on recording day, which is why the demo video uses OpenAI.
- Free-tier chat models get overloaded (503) at busy times.
- Google retires model names without notice. `gemini-2.5-flash` was listed by
  the API but returned 404.

A hosted paid key, DIAL, or the local Ollama configuration removes all of these
problems with no code change.

**Retrieval metrics are not answer metrics.** hit@k measures whether the right
document reached the context window. Faithfulness, citation correctness and
refusal behaviour are checked only by the `answer_contains` /
`answer_must_not_contain` assertions under `--with-answers`, which need an LLM
and are coarse string checks, not a judge model.

**No reranker.** A cross-encoder over the fused candidates would likely fix q34
and lift MRR, at the cost of another model dependency and ~100 ms per query.
Not implemented.

**Refusal is prompt-dependent.** With the score gate disabled (§7), nothing
mechanical stops an out-of-scope question from being answered — only the system
prompt's grounding instruction. Three out-of-scope questions in the eval set
exercise it, including one topically adjacent hard negative ("who won the 2025
Kazakh film award for best director?").

**Injection defence is mitigation, not proof.** Fencing plus an instructed
boundary plus annotation raises the bar; it is not a guarantee, and the defence
is only as good as the model's instruction-following. The demo script measures
the specific failure mode on this specific payload.

**No conversational memory beyond four turns**, no streaming, no auth on the UI,
and embedded Qdrant locks its storage directory — so the CLI and Streamlit
cannot both hold `QDRANT_MODE=local` at once. Use the Docker mode for anything
concurrent.

**Document scope.** The two derived notes are compiled from the syllabuses
alone. Genuine institutional policy — the NU grading scale that PHYS 421 points
to, the Student Code of Conduct, the registrar's calendar — is not in the corpus,
and the system is built to say so rather than fill the gap.

---

## Appendix A — requirement checklist

| # | Requirement | Where |
|---|---|---|
| 1 | Project description `.md` | this file |
| 2 | Source data files prepared | `data/source/` (originals), `data/annotations/` (metadata + markers), `data/authored/` (translation + derived notes), `data/raw/` (generated dataset), `scripts/convert_sources.py`, `scripts/verify_dataset.py` |
| 3 | Local DB with vector search | `docker-compose.yml` (Qdrant on :6333); `syllabus_rag/vectordb.py`; embedded fallback via `QDRANT_MODE=local` |
| 4 | Embeddings client | `syllabus_rag/embeddings.py` — OpenAI `text-embedding-3-small` 1536-d (demo) / Gemini `gemini-embedding-001` 1536-d (evaluation) / DIAL / offline hashing |
| 5 | DB filled by automation | `syllabus_rag/ingest.py`, `python -m syllabus_rag.cli ingest`; writes `data/index_report.json` |
| 6 | LLM client | `syllabus_rag/llm.py` — OpenAI `gpt-4o-mini` (demo) / Gemini `gemini-3.5-flash-lite` (evaluation) / DIAL / offline extractive |
| 7 | UI | `syllabus_rag/app.py` (Streamlit) and `syllabus_rag/cli.py` (CLI) |
| 8 | Joined RAG system | `syllabus_rag/rag.py` — embed → hybrid search → fenced context → LLM → cited answer |
| 9 | Video | link at the top of this file; shot list in `docs/VIDEO.md` |

Per-step commits: `scripts/init_git.sh` builds a history with one commit per
requirement. A fuller map, including verification commands, is in
[docs/GRADING.md](docs/GRADING.md).

## Appendix B — references

- Qdrant hybrid queries and sparse vectors with IDF modifier — <https://qdrant.tech/documentation/concepts/hybrid-queries/>
- OpenAI embedding models and dimension shortening — <https://openai.com/index/new-embedding-models-and-api-updates/>
- Reciprocal Rank Fusion (Cormack, Clarke & Büttcher, 2009)
- KazQAD: Kazakh open-domain QA and retrieval dataset — <https://arxiv.org/abs/2404.04487>
- Kazakh retrieval benchmarks comparing morphological lexical methods with multilingual dense models — <https://huggingface.co/datasets/Tim2190/kaz-rag-search-benchmark>
- Multilingual embedders for Central Asian languages (multilingual-E5, BGE-M3, EmbeddingGemma derivatives) — <https://arxiv.org/abs/2611.11471>
- OWASP LLM01: Prompt Injection — <https://genai.owasp.org/llmrisk/llm01-prompt-injection/>
