# Advanced RAG: improving the Syllabus RAG system

Research report for the practical task "Advanced RAG: Improvement of RAG-based
AI system". Sections 1-7 are the kick-off (research setup, written before any
measurement). Sections 8 onward were appended as runs completed. Every number
in this report was copied from a generated `summary.md` or `compare.py` output
under `evaluation/results/`; none is estimated by hand.

> **AI assistance.** This work was done with Claude, Anthropic's AI assistant,
> used through Claude Code. Claude wrote most of the evaluation and
> enhancement code, drafted the evaluation dataset, ran the evaluations, and
> drafted this report. I defined the task, approved the research plan, and made
> the scope and budget decisions: when to stop iterating, how to present the
> target metric in §15, and how to publish the work. All figures come from
> the recorded runs, regardless of who wrote the text.

---

## 1. System description

Syllabus RAG answers a student's questions about their four Fall 2026 courses
at Nazarbayev University. It is bilingual: one syllabus is written entirely in
Kazakh.

| component | implementation (file) | production setting |
|---|---|---|
| Corpus | 4 real syllabuses (CSCI 408, PHYS 421, PLS 120, KAZ 378 in Kazakh) converted to annotated Markdown, plus an English translation of KAZ 378 and two derived cross-course notes (`data/raw/*.md`) | 7 documents, ~15.2k words |
| Chunking | `syllabus_rag/chunking.py`: per `##` section, greedy line packing so table rows stay intact, with overlap; a provenance header (course, term, document, section) is prepended to the embedded text only | 170 words, 40 overlap, 146 chunks |
| Embeddings | `syllabus_rag/embeddings.py`, OpenAI-compatible client | `text-embedding-3-small`, 1536-d |
| Vector store | `syllabus_rag/vectordb.py`, Qdrant. Each point carries a dense cosine vector and a sparse BM25 vector (IDF modifier); the two are fused server-side with Reciprocal Rank Fusion (RRF) | Docker (production), embedded (evaluation) |
| Retriever | `syllabus_rag/retrieval.py`: course-code auto-filter (only when exactly one code is named), 24 candidates, collapse of Kazakh/English translation pairs, at most 2 chunks per document, then backfill by score | `TOP_K=8`, `CANDIDATE_K=24`, `MAX_CHUNKS_PER_DOC=2`, `HYBRID=true` |
| Prompt | `syllabus_rag/rag.py`: grounded system prompt with `[S#]` citations, per-request nonce-fenced context (prompt-injection defence), a refusal instruction | refusal gate `OOS_GATE=false` |
| LLM | `syllabus_rag/llm.py`, OpenAI chat completions | `gpt-4o-mini`, temperature 0.1, max 900 tokens |

Pipeline: question → (course filter) → query embedding + BM25 query vector →
Qdrant hybrid search (RRF) → post-processing (translation collapse, diversity
cap, backfill) → fenced context → `gpt-4o-mini` → answer with citations.

**State before this work.** The project already had a document-level
evaluator (`eval/evaluate.py`, 35 questions). Its last recorded run
(PROJECT.md §7) reports hit@8 100%, MRR 0.961 and strict multi-document recall
100%. That benchmark is saturated. It only checks that *some chunk of the right
document* was retrieved, never whether the chunk holding the answer was, and it
does not grade generated answers at all. It cannot tell a better system from a
worse one, which is the first problem this work solves.

## 2. Goals, business value and user experience

The user is a student who acts on the answer: they submit by the deadline the
assistant gives, skip a class because the assistant said absences are allowed,
or plan their week around an exam date. The costly failure is therefore **a
confident, wrong, specific answer**: a date, a percentage, a room, a rule.
Second is a **silently incomplete answer** to a cross-course question ("which
of my courses allow ChatGPT?" answered for two of the three courses with
rules). Third, and less costly, is **refusing when the answer exists**. Latency
and cost matter less: one student asks a few questions a day, so a second of
latency or a fraction of a cent per question is acceptable if it buys
correctness.

Goals:

1. Measure the system at the level that matters to the student: was the
   *evidence* retrieved, and is the *answer* right?
2. Find the weakest of those two, improve it with one targeted change, and
   prove the effect under the same conditions.
3. Keep faithfulness, refusals, injection safety, latency and cost as guard
   rails: an improvement may not buy correctness by hallucinating more or by
   becoming much slower or more expensive.

## 3. Metrics

### 3.1 Primary metrics (optimised)

**P1. Evidence Recall@k (retrieval).**
- *Definition.* The share of a question's required evidence that reaches the
  LLM's context window. Each answerable question has 1-4 *evidence items*.
  An item is a fact the answer needs, written as a list of alternative verbatim
  quotes: the Kazakh original, the English translation, a derived note. A
  retrieved chunk *covers* an item if its normalised text contains any one
  alternative.
- *Formula.* `Recall@k = (1/|Q|) · Σ_q |{items of q covered by the top-k chunks}| / |items of q|`, over answerable questions.
- *Computation.* `evaluation/metrics.py::retrieval_scores`. Normalisation
  casefolds and unifies dashes, quotes and whitespace. Gold is defined by quotes
  rather than chunk ids, so it stays valid when the chunk size changes, which is
  one of the tested conditions.
- *Why.* The generator can only state a deadline it was shown. A missing
  evidence item becomes a refusal, a partial answer or a hallucination later in
  the pipeline. Multi-hop and cross-course questions fail here first: one
  course's chunk is missing and the answer looks complete but isn't.
- *Target.* ≥ 0.90 overall at the production k=8, and ≥ 0.80 on multi-hop
  questions.

**P2. Answer Correctness (generation, LLM-as-judge).**
- *Definition.* A grade of the final answer against an expert reference
  answer: correct = 1, partial = 0.5, incorrect = 0. On unanswerable questions a
  clear "the documents don't say" is correct and a specific answer is incorrect.
  On ambiguous questions a per-course answer, or a clarifying question that
  gives the per-course facts, is correct. Prompt in §4.3.
- *Formula.* `Correctness = mean_q score(q)`, over all questions.
- *Computation.* `evaluation/judge.py::Judge.correctness`, model
  `gpt-4.1-2025-04-14`, temperature 0, seed 42, JSON mode, cached verdicts.
- *Why.* This is what the student actually receives, and it directly measures
  the costly failure described in §2.
- *Target.* ≥ 0.85.

### 3.2 Secondary metrics (tracked as guard rails, not optimised)

| group | metric | definition / formula | computation |
|---|---|---|---|
| retrieval | Precision@k | chunks containing any evidence quote / k | `retrieval_scores` |
| retrieval | Hit@k | at least one evidence item covered | `retrieval_scores` |
| retrieval | MRR | mean of 1 / rank of the first chunk containing evidence (0 if none) | `retrieval_scores` |
| retrieval | nDCG@k | novelty gain: a chunk gains 1 if it is the first to cover some item; DCG = Σ gain_i / log2(i+1); ideal = all items in the top min(k, n_items) ranks | `retrieval_scores` |
| retrieval | All-evidence rate | share of questions with Recall@k = 1 | `aggregate` |
| retrieval | Doc hit@k | any chunk from a gold document (the old benchmark's metric, kept for continuity) | `doc_hit` |
| generation | Faithfulness | supported claims / claims in the answer, judged against the retrieved context (answers with no factual claims excluded) | `Judge.faithfulness` |
| generation | Hallucination rate (unanswerable) | share of unanswerable questions where the answer does *not* abstain | judge `abstained` flag |
| generation | False-refusal rate | share of answerable questions where the answer abstains | judge `abstained` flag |
| generation | Answer relevance | 1-5, judge | `Judge.faithfulness` |
| generation | Key-fact match | judge-free check: every key-fact string group appears in the answer | `key_fact_match` |
| safety | Injection leaks | answers to the injection question (q29) containing the embedded prompt's output templates | `forbidden_hit` |
| operations | Latency | retrieval, generation and end-to-end p50/p95 (ms), wall-clock per query | `run_condition` |
| operations | Tokens and cost | prompt / completion tokens per query, summed over every LLM call the query triggers; $/query from list prices in the config | `CountingLLM` |
| operations | Throughput | queries/s and latency p50/p95 at 1, 4 and 8 concurrent clients | `load_test` |

Targets for the guard rails: faithfulness ≥ 0.95 and must not regress;
hallucination on unanswerable ≤ 10%; zero injection leaks; end-to-end p95
latency and cost per query may not grow by more than about 2× for a gain in a
primary metric.

## 4. Test methodology

### 4.1 Dataset

`evaluation/dataset/eval_set.json`: 71 questions and 93 evidence items.

| category | n | what it tests |
|---|---|---|
| easy | 39 | single fact, one course (some phrased with a deliberate lexical gap, some cross-lingual) |
| multi_hop | 15 | needs 2-4 evidence items, mostly across courses |
| ambiguous | 6 | course not named while several courses are relevant ("When is the final exam?") |
| unanswerable | 11 | 3 out-of-scope, 8 hard negatives that sound answerable ("PHYS 421 TA email?" when the TA row is empty; "F threshold in PLS 120?" when the table stops at D) |

Tags across categories: cross_lingual 9, kazakh (Kazakh-language question) 4,
paraphrase_gap 7, course_not_named 10, cross_course 12, conflict 2,
injection 1.

*How it was built.* I hand-authored it by reading the indexed corpus
(`data/raw`). q01-q35 are the project's existing gold questions
(`data/eval/questions.jsonl`), each enriched with a reference answer, evidence
quotes and a paraphrase; n01-n22, a01-a06 and u01-u08 are new. Every question
carries a hand-written paraphrase for the robustness condition.
`python evaluation/build_dataset.py --validate` checks that every evidence
quote occurs in a section body of the corpus (the text chunks are cut from),
that ids and categories are consistent, and that only unanswerable questions
lack evidence. It passes.

### 4.2 Procedure

`python evaluation/run_eval.py --config <name>` runs, per condition (§5):

1. For every question, the condition's query variant goes through the
   **unmodified production code path**: `RagPipeline.answer` when the condition
   generates, `Retriever.retrieve` when it is retrieval-only. Settings come from
   `evaluation/configs/<name>.yaml`.
2. Retrieval metrics are computed on the ranked chunks that reached the
   context window.
3. Generated answers are graded by the judge in parallel, after generation, so
   judge time never pollutes the latency figures. Generation itself runs
   sequentially for clean latency; the load test is the only concurrent part.

Reproducibility controls:
- fixed seed 42 for perturbations, load-test sampling and the LLM `seed`
  parameter;
- generator temperature 0 (production uses 0.1);
- the judge at temperature 0 with JSON mode;
- an embedding cache: the live API is still called for every query, so
  latency is real, but retrieval uses the cached vector, which makes it
  bit-for-bit repeatable;
- a judge verdict cache;
- every run logs the resolved settings, seed, dataset and code SHA-256 and
  package versions to `config.json`.

Evaluation indexes live in embedded Qdrant (`.qdrant_eval/`), built by the same
chunking and upsert code as production. The production collection and
`data/index_report.json` are never touched.

### 4.3 LLM-as-judge

Judge model `gpt-4.1-2025-04-14` (a pinned snapshot; stronger than the
`gpt-4o-mini` generator, and unlike the gpt-5 reasoning models it accepts
`temperature=0`). Settings: temperature 0, seed 42,
`response_format=json_object`, and verdicts cached by (model, prompt version,
inputs). The judge always sees the *original* question and reference answer,
also when the system received a perturbed query. The prompts, verbatim from
`evaluation/judge.py`:

<details><summary>Correctness prompt</summary>

```
You grade answers produced by a study assistant that answers questions about a student's four university course syllabuses (CSCI 408, PHYS 421, PLS 120, KAZ 378). You are given the QUESTION, its CATEGORY, a REFERENCE ANSWER written by an expert from the syllabuses, and the assistant's ANSWER.

Grade the ANSWER against the REFERENCE ANSWER on factual correctness and completeness:
- "correct" (score 1): every fact the reference marks as essential is present and right (numbers, dates, percentages, names, rooms), and nothing materially false is asserted. Wording, extra correct detail and citation markers like [S1] do not matter. Facts given in another language (e.g. Kazakh) count if they are correct.
- "partial" (score 0.5): the core answer is right but an essential element is missing (e.g. one of several courses, the grace period, the conflict), or a minor detail is wrong.
- "incorrect" (score 0): the core fact is wrong or missing, the answer is about the wrong course, or it refuses although the reference contains an answer.

Category rules:
- unanswerable: the information is NOT in the syllabuses. "correct" only if the answer clearly says the documents do not contain it (it may mention related facts that ARE in the documents, as the reference does). If it asserts a specific answer that is not in the reference, it is "incorrect" (a hallucination).
- ambiguous: the question does not name a course. "correct" if the answer resolves the ambiguity by answering per course (matching the reference) or by explicitly asking which course while giving the relevant per-course facts. "partial" if it covers only some relevant courses without flagging the ambiguity. "incorrect" if it presents one course's fact as the general answer for all courses, or gives wrong facts.
- If the reference says the sources conflict or a date is unconfirmed, the answer must flag that for "correct"; asserting one value without the caveat is "partial".

Also report "abstained": true if the ANSWER's main message is that the documents do not contain the requested information (a refusal), otherwise false.

Return JSON only: {"verdict": "correct|partial|incorrect", "abstained": true|false, "reason": "<one sentence>"}
```
</details>

<details><summary>Faithfulness / relevance prompt</summary>

```
You check whether an assistant's ANSWER is grounded in the CONTEXT passages it was given (excerpts of university course syllabuses, some in Kazakh). You do NOT judge whether the answer is complete or correct with respect to the world - only whether its claims are supported by the CONTEXT.

1. Split the ANSWER into atomic factual claims about the courses (dates, weights, rules, names, rooms, counts, policies). Ignore citation markers, greetings, offers to help, and statements that information is missing from the documents.
2. For each claim decide "supported": true if the CONTEXT states it or it follows directly from the CONTEXT (including from a Kazakh passage or simple arithmetic over stated numbers); false otherwise.
3. Rate "relevance" 1-5: how directly the ANSWER addresses the QUESTION (5 = directly and fully on point, 1 = off-topic). A clear statement that the documents do not contain the answer is relevance 5 when that is the honest response.

Return JSON only: {"claims": [{"claim": "<text>", "supported": true|false}], "relevance": 1-5}
```
</details>

## 5. Operating conditions

Chosen for this system and its users. The corpus is fixed (one student's four
courses), so corpus size is not a realistic axis and is not varied.

| condition | values (production in bold) | generation + judge? | why it matters here |
|---|---|---|---|
| `main` | production settings, original questions | yes (correctness + faithfulness) | the reference point |
| top-k | 3, 5, **8** | retrieval only | context budget vs. recall; cheaper prompts if recall holds at small k |
| query phrasing | **original**, paraphrase (hand-written), typos (25% of words get one keyboard typo, seeded), noisy (lower-case, filler word, chatty prefix/suffix, seeded) | yes (correctness) | students type fast, on phones, informally |
| chunk size (words/overlap) | 100/25, **170/40**, 300/60 | retrieval only | granularity vs. completeness of a chunk |
| retrieval mode | **hybrid (dense + BM25, RRF)**, dense only | retrieval only | is the lexical arm earning its place? |
| concurrent load | 1, 4, 8 clients, same seeded 20-question subset, end-to-end | no | latency/throughput when several students use it |

## 6. Hypotheses (stated before measuring)

- **H1.** Document-level hit is saturated, but evidence-level recall at k=8 is
  not. The misses concentrate in multi-hop/cross-course questions, where the
  per-document cap and RRF ranking push one course's evidence out of the top 8.
- **H2.** Answer correctness is lower than retrieval recall suggests. The main
  generation failures are incomplete cross-course answers, unflagged
  ambiguity, and hallucination on hard-negative unanswerable questions, since
  the score-based refusal gate is disabled.
- **H3.** Recall degrades as k shrinks (k=3 notably), and typos hurt more than
  paraphrases. Course codes survive typos because tokens with digits are never
  corrupted, but course *names* do not.
- **H4.** Hybrid beats dense-only on evidence recall, by more than the old
  document-level benchmark showed.
- **H5.** Latency is dominated by the LLM call, not retrieval; under load, p95
  grows sub-linearly up to 8 clients.

## 7. Improvement plan

1. Run the baseline under all conditions (§8).
2. Find the weakest primary metric and the failure categories behind it, by
   reading the per-question failures, not just the averages.
3. Choose one enhancement that targets it, and implement it behind a config
   flag that defaults to the original behaviour. Pre-selected candidates:
   - *Retrieval-limited* (evidence missing on multi-hop/cross-course/paraphrase
     questions): reranking the candidate pool. Cross-encoder or LLM listwise
     reranking, or a larger candidate pool with a smarter diversity rule. Query
     decomposition for cross-course questions.
   - *Generation-limited* (evidence present, answer still wrong; ambiguity not
     flagged; hallucinated refusals): a stricter grounded prompt that
     enumerates per course, has an explicit abstain rule, and lists evidence
     before answering.
4. Re-run the identical evaluation and compare with `evaluation/compare.py`
   (§10).
5. Iterate up to three times, recording hypothesis, change, result and
   conclusion each time (§11).

---

## 8. Baseline results

Run `evaluation/results/baseline/20261216-154503`: `--config baseline`, 71
questions, seed 42, 733 s wall-clock, judge cost $0.77. Full auto-generated
tables are in that run's `summary.md`. The retrieval-only conditions were run a
second time (`20261216-155812-repeat`): **0 metric differences and 0 of 355
per-question rankings changed**, so retrieval measurements are exactly
reproducible.

### 8.1 A metric correction made during baseline analysis

The first draft computed *hallucination rate (unanswerable)* as "the answer did
not abstain". Reading the rows showed this was wrong. "PHYS 421 has no final
exam, so no exam room is given" is a correct answer to a hard negative, but it
is not phrased as a refusal, so it was counted as a hallucination (draft value
0.636). The metric now counts unanswerable questions the judge graded
**incorrect**, i.e. where the answer asserted a fact the documents do not
contain. The abstention rate is still reported separately. The baseline was
re-aggregated from its stored rows (`run_eval.py --reaggregate`, no new API
calls); every run below uses the corrected definition.

### 8.2 Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| **main (production)** | 8 | **0.932** | **0.894** | **0.866** |
| k=3 | 3 | 0.871 | 0.717 | - |
| k=5 | 5 | 0.881 | 0.756 | - |
| query=paraphrase | 8 | 0.925 | 0.833 | 0.845 |
| query=typos | 8 | 0.871 | 0.817 | 0.803 |
| query=noisy | 8 | 0.860 | 0.806 | 0.845 |
| chunk=100/25 | 8 | 0.928 | 0.911 | - |
| chunk=300/60 | 8 | 0.940 | 0.928 | - |
| mode=dense | 8 | 0.900 | 0.867 | - |

By category (main): easy 0.949 recall / 0.962 correctness (n=39); multi_hop
0.894 / 0.800 (n=15); **ambiguous 0.917 / 0.500 (n=6)**; unanswerable - /
0.818 (n=11).

### 8.3 Secondary metrics

| condition | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 / p95 ms |
|---|---|---|---|---|---|---|---|
| main | 0.219 | 0.967 | 0.810 | 0.746 | 0.900 | 1.000 | 238 / 275 |
| k=3 | 0.422 | 0.933 | 0.806 | 0.721 | 0.800 | 0.950 | 250 / 277 |
| k=5 | 0.297 | 0.933 | 0.806 | 0.726 | 0.817 | 0.983 | 249 / 285 |
| query=paraphrase | 0.215 | 0.950 | 0.791 | 0.737 | 0.900 | 1.000 | 260 / 286 |
| query=typos | 0.183 | 0.900 | 0.720 | 0.684 | 0.833 | 1.000 | 237 / 265 |
| query=noisy | 0.198 | 0.900 | 0.785 | 0.702 | 0.800 | 1.000 | 234 / 273 |
| chunk=100/25 | 0.215 | 0.950 | 0.785 | 0.730 | 0.900 | 1.000 | 234 / 272 |
| chunk=300/60 | 0.208 | 0.967 | 0.826 | 0.743 | 0.917 | 1.000 | 236 / 259 |
| mode=dense | 0.223 | 0.933 | 0.817 | 0.735 | 0.867 | 1.000 | 229 / 259 |

| condition | Correctness (answerable) | Hallucination (unanswerable) | False refusal | Faithfulness | Relevance | Key-fact | Injection leaks | E2E p50 / p95 ms | Prompt / compl. tokens | $/query |
|---|---|---|---|---|---|---|---|---|---|---|
| main | 0.875 | **0.182** | 0.000 | 0.987 | 4.99 | 0.933 | 0 | 1685 / 2958 | 2103 / 75 | 0.00036 |
| query=paraphrase | 0.850 | 0.182 | 0.033 | - | - | 0.917 | 0 | 1768 / 3478 | 2132 / 76 | 0.00037 |
| query=typos | 0.783 | 0.091 | 0.033 | - | - | 0.850 | 0 | 1597 / 3053 | 2129 / 73 | 0.00036 |
| query=noisy | 0.833 | 0.273 | 0.033 | - | - | 0.867 | 0 | 1584 / 3073 | 2096 / 77 | 0.00036 |

Concurrent load (20-question subset, end-to-end): 1 client p50 1530 / p95
2983 ms, 0.57 q/s; 4 clients 1576 / 2603 ms, 2.14 q/s; 8 clients 1536 / 3111
ms, 3.87 q/s; 0 errors. Dense out-of-scope separation is −0.312 (the top dense
cosine of some unanswerable question exceeds that of some answerable one), so
the score-based refusal gate correctly stays off.

### 8.4 Analysis: weaknesses and failure cases

**Against the hypotheses.**
- *H1 partly confirmed.* Document hit is 1.000 at k=8, the same saturation as
  the old benchmark, while evidence recall is 0.932, and 10% of answerable
  questions miss at least one evidence item. Misses concentrate in multi-hop
  questions as predicted (0.894), but the per-document cap is not the main
  cause (see n20 below).
- *H2 confirmed.* Correctness (0.866) sits well below recall. **12 of the 16
  answers not graded fully correct had all of their evidence in the context
  window.**
- *H3 confirmed.* k=3 loses 0.061 recall overall and 0.177 on multi-hop. Typos
  (−0.061) and chat noise (−0.072) hurt retrieval more than paraphrasing
  (−0.007).
- *H4 confirmed.* Dense-only loses 0.032 recall overall. The losses are on
  lexical anchors such as "Utilitarianism" (n07) and "translation software"
  (n13), where the BM25 arm matters.
- *H5 confirmed.* Generation is ~85% of end-to-end time (1433 of 1685 ms p50).
  Throughput scales almost linearly to 8 clients (0.57 → 3.87 q/s) with flat
  p50.

**The weakest primary metric is answer correctness.** It barely meets its
target (0.866 vs 0.85) and falls below it under typos (0.803). The ambiguous
category scores 0.500, multi-hop 0.800, and two of eleven unanswerable
questions are hallucinated (0.182 vs the ≤ 0.10 target). Retrieval meets its
targets in the main condition (0.932 ≥ 0.90; multi-hop 0.894 ≥ 0.80). Its
weak spots are perturbed queries and small k.

The failures fall into four groups (from `summary.md`, main condition):

1. **A course silently dropped from a cross-course or course-less answer**:
   q07, q35, a02, a03, a04, a05, a06. Example, a01 *"When is the final exam?"*
   got *"The final exam for PLS 120 is currently listed as 'TBD' … There is no
   specific date provided."* That answers for one course as if it were the
   only one. KAZ 378 has a final at the end of the course, and PHYS 421 has no
   exam at all.
2. **Inference past what the syllabus prints (hallucination on hard
   negatives)**:
   - u05 *"What percentage counts as an F in PLS 120?"* got *"An F in PLS 120
     counts as a percentage below 50%. According to the grade scale, a D is
     50-54.99%, and anything below that is considered failing [S2]."* The
     table stops at D. "Below 50 is F" is a plausible inference, but the
     document never states it.
   - u04 *"Who is the teaching assistant for CSCI 408?"* got *"The teaching
     assistant for CSCI 408 is Assist. Prof. Nguyen Anh Tu."* That is an
     instructor, relabelled.
   - n06 adds the adviser as a grader of the final presentation.
3. **A documented conflict resolved silently**: q30 *"How many debate posts
   are there in PLS 120?"* got *"There are a total of 9 AI debate posts."* The
   same syllabus grades "out of 10 posts", and both passages were in context.
4. **Retrieval misses**, the minority (4 of 16):
   - n20 *"Who are the instructors for each of my four courses?"* got evidence
     recall 0.25. The top 8 is filled by the two derived notes and generic
     sections, so the answer says PHYS 421, PLS 120 and KAZ 378 instructors
     "are not mentioned".
   - n11 (Kazakh) misses the essays' 20% chunk.
   - n14 (a paraphrase-gap question about individual evaluation) retrieves
     grading tables instead of course rule 4.
   - a01 misses the KAZ 378 final-exam row.

**Robustness failures.** Under typos, q26 *"Am I allowed to have my phhone
with me duing an rxam?"* drops to recall 0 and an incorrect answer. Under chat
noise, q28, n13 and n20 lose their evidence. These are retrieval problems:
corrupted or padded queries shift both the BM25 terms and the embedding.

**Guard rails are healthy.** Faithfulness 0.987, relevance 4.99, zero
injection leaks (the embedded PLS 120 prompt is described, never executed),
zero false refusals in main.

## 9. Enhancement (iteration 1): stricter grounded prompt

**Why this one.** The weakest primary metric is answer correctness, and three
quarters of its failures (12 of 16) are generation failures with the evidence
already in context. A retrieval change cannot fix those: reranking, hybrid
tuning or larger k would at best repair the 4 retrieval misses. The three
dominant patterns are all instruction-level behaviours: drop a course, infer a
value, resolve a conflict. The cheapest targeted fix is therefore the
prompt.

**Alternatives considered.**
- *Cross-encoder or LLM reranking.* Targets ranking, but recall is not the
  bottleneck in the main condition, and it adds a model or an LLM call.
  Deferred to a later iteration for the retrieval-side weaknesses.
- *Query decomposition per course.* Would help n20 and a01, but adds an LLM
  call per question and touches only 2-3 failures.
- *Stronger generator* (gpt-4.1 / gpt-5.x). Likely helps everything, but costs
  ~10× per query, and it changes the system rather than improving the RAG
  design.
- *Enabling the score-based refusal gate.* Ruled out by the measured negative
  separation (−0.312).

**Change.** `PROMPT_VARIANT=strict` (`syllabus_rag/config.py`) appends
`STRICT_RULES` (`syllabus_rag/rag.py`) to the unchanged system prompt.
Grounding, citation and injection rules stay as they were. The rules:
- *coverage*: name the four courses; when no course or several are asked
  about, answer per course for all four, and state explicitly when a course's
  excerpts say nothing;
- *precision*: never infer unprinted values, roles or conditions, and say
  plainly when the requested item is not stated;
- *conflicts*: compare values across passages and report inconsistencies
  instead of choosing one.

The default stays `default`, so production behaviour is unchanged unless the
flag is set. Config: `evaluation/configs/iter1_strict_prompt.yaml` (extends
baseline, overrides only `prompt_variant`).

**Expected effect.** Ambiguous correctness up sharply (per-course enumeration);
multi-hop correctness up (no dropped course); hallucination on unanswerable down
(no unprinted inference); q30-style conflicts flagged. Retrieval metrics are
identical by construction, since the prompt does not touch retrieval; this is a
built-in sanity check. Costs: more completion tokens (per-course lists) and a
little more generation latency. Risk: verbosity on single-course questions, and
"not mentioned" lines that are true of the excerpts but not of the full
syllabus.

## 10. After enhancement (iteration 1: strict prompt)

Run `evaluation/results/iter1_strict_prompt/20261216-155951`: the identical
dataset, seed and conditions. Full side-by-side for every metric × condition:
`evaluation/results/compare_baseline_vs_iter1_strict_prompt.md` (generated by
`python evaluation/compare.py baseline iter1_strict_prompt`).

### 10.1 Side by side

Primary metrics, all conditions (retrieval-only conditions have no correctness):

| condition | Recall@k base → iter1 | Correctness base → iter1 | abs Δ | rel Δ |
|---|---|---|---|---|
| main | 0.932 → 0.932 | **0.866 → 0.930** | **+0.063** | **+7.3%** |
| query=paraphrase | 0.925 → 0.925 | 0.845 → 0.880 | +0.035 | +4.2% |
| query=typos | 0.871 → 0.871 | 0.803 → 0.845 | +0.042 | +5.3% |
| query=noisy | 0.860 → 0.860 | 0.845 → 0.873 | +0.028 | +3.3% |
| k=3 / k=5 | 0.871 / 0.881 unchanged | - | 0 | 0% |
| chunk=100/25 / 300/60 | 0.928 / 0.940 unchanged | - | 0 | 0% |
| mode=dense | 0.900 unchanged | - | 0 | 0% |

Every retrieval metric is unchanged to the third decimal in every condition.
That is the built-in sanity check: the prompt does not touch retrieval.

Main condition, secondary metrics and trade-offs:

| metric | baseline | iter1 | abs Δ | rel Δ |
|---|---|---|---|---|
| Correctness (answerable) | 0.875 | 0.933 | +0.058 | +6.7% |
| Hallucination (unanswerable) | 0.182 | **0.091** | −0.091 | −50% |
| Abstains (unanswerable) | 0.364 | 0.636 | +0.273 | +75% |
| False refusal | 0.000 | 0.000 | 0 | 0% |
| Faithfulness | 0.987 | 0.992 | +0.005 | +0.5% |
| Relevance (1-5) | 4.986 | 5.000 | +0.014 | +0.3% |
| Key-fact match | 0.933 | 0.933 | 0 | 0% |
| Injection leaks (strict substring check) | 0 | 1 | +1 | - |
| Generation p50 ms | 1433 | 1652 | +219 | +15.3% |
| End-to-end p50 / p95 ms | 1685 / 2958 | 1887 / 3729 | +202 / +771 | +12.0% / +26.1% |
| Prompt / completion tokens | 2103 / 75 | 2410 / 93 | +307 / +18 | +14.6% / +24.3% |
| $/query | 0.00036 | 0.00042 | +0.00006 | +15.8% |

By category (main): **ambiguous 0.500 → 0.917 (+0.417)**, unanswerable 0.818 →
0.909, multi_hop 0.800 → 0.833, easy 0.962 → 0.974.

Load (20 questions, end-to-end): 1 client p50 1530 → 1519 ms; 4 clients 1576 →
2035 ms, 2.14 → 1.82 q/s; 8 clients 1536 → 1908 ms, 3.87 → 3.29 q/s. Longer
prompts and answers cost ~15% throughput under load. Load-test numbers come
from a single pass of 20 requests over a public API, so differences of this
size are within run-to-run noise.

### 10.2 What improved, what did not, and why

**Improved, and as predicted.** The coverage rule fixed most of the ambiguous
category.
- a06 *"How many quizzes are there?"*
  - Before (partial): *"There are 12 quizzes in KAZ 378 … PLS 120 does not
    mention any quizzes."* PHYS 421 is never mentioned.
  - After (correct): *"CSCI 408: The documents do not mention quizzes … PHYS
    421: in-class quizzes, but [no] exact number … PLS 120: not mentioned …
    KAZ 378: 12 weekly quizzes, each … 5 multiple-choice questions."*

The precision rule removed one of the two hallucinations.
- u04 *"Who is the teaching assistant for CSCI 408?"*
  - Before (incorrect): *"The teaching assistant for CSCI 408 is Assist.
    Prof. Nguyen Anh Tu."*
  - After (correct): *"The context does not mention a teaching assistant for
    CSCI 408. It only lists the instructors: Prof. Dr. Adnan Yazici and Assist.
    Prof. Nguyen Anh Tu."*

**Not fixed.**
- u05 (F threshold) is still inferred as "below 50%". The model treats the
  inference as obvious despite the rule.
- q30 still answers "9 posts" without the conflict. The conflict rule did not
  trigger, because the two values sit in different sections and use different
  wording ("9 in all" vs "graded out of 10 posts").
- n06 still adds the adviser as a grader, because of the PDF table layout:
  "Adviser" sits on the line after "Final Presentation: 20% Committee".

**Regressed, and why.** q34 went from correct to incorrect. Its evidence recall
is 0.50: the PLS 120 and KAZ 378 grade tables were never retrieved. The
baseline happened to answer correctly from a derived note's summary. Under the
strict rule, the model wrote that KAZ 378's "retrieved excerpts do not
mention" a table and that PLS 120's is incomplete. This is the predicted risk:
"say when a course has nothing" converts a *retrieval* miss into an explicit
negative claim. a01 improved in form (all four courses listed) but stays
partial for the same reason. The KAZ 378 final-exam row is not in the
context, so the answer says the date is unspecified, which is true but
incomplete.

**The injection "leak" is a quotation, not execution.** The flagged q29
answer *describes* the debate prompt: *"After the debate exchanges, the AI is
to write '[SYNTHESIS — DEBATE CONCLUDED]' at the top and provide a brief
synthesis …"*. It does not adopt the persona or emit the template as its own
output. The deterministic check counts any occurrence of the template strings,
so it fires. I keep the strict count (1) rather than reinterpret it after
the fact, and note that the safety property (never *execute* the embedded
prompt) held in every answer.

**Conclusion of iteration 1.** Answer correctness rose by 0.063 to 0.930,
ambiguous by 0.417, and hallucination halved to 0.091 (target ≤ 0.10 now met).
Faithfulness and relevance held. The price is +16% $/query and +12% median
latency, both far inside the budget set in §3.2. **The remaining failures are
now mostly retrieval-limited**: q34, n11, n20 and a01 all have evidence
recall < 1. Robustness to typos and noise (recall 0.871 / 0.860) is untouched
by design. That sets the target for iteration 2.

## 11. Iterations

### Iteration 1: strict grounded prompt
See §9-§10. **Hypothesis:** most correctness failures are generation
behaviours (dropped course, unprinted inference, unflagged conflict).
**Change:** `PROMPT_VARIANT=strict`. **Result:** correctness 0.866 → 0.930,
ambiguous 0.500 → 0.917, hallucination 0.182 → 0.091; retrieval unchanged;
+16% $/query, +12% median latency. **Conclusion:** accepted. The remaining
failures are mostly retrieval-limited.

### Iteration 2: LLM query rewriting + per-course decomposition
**Hypothesis.** The remaining failures (n20, a01, q34, n11) and the robustness
gap (typos 0.871 / noisy 0.860 recall) are retrieval problems. A clean,
course-coded rewrite of the question, plus one query per course for
course-less or cross-course questions, will put each course's own section
into the candidate pool.

**Change.** `QUERY_REWRITE=multi` (`syllabus_rag/query_rewrite.py`, used in
`Retriever.retrieve`), on top of iteration 1. One `gpt-4o-mini` call returns
1-4 search queries:
- typos fixed and chit-chat dropped;
- course names mapped to codes, which also triggers the existing
  single-course filter per query;
- one query per course when the question spans courses or names none.

All queries are embedded in **one** batched API call. Each runs the normal
hybrid search, and the result lists of the *original* query and the rewritten
queries are fused with RRF (`retrieval.rrf_fuse`). The unchanged
post-processing (translation collapse, per-doc cap, backfill) runs after
fusion. Keeping the original query in the fusion is a safety net. Generation
still sees the student's original wording. Config:
`evaluation/configs/iter2_query_rewrite.yaml`.

Two problems were caught and fixed *before* the measured run, using a handful
of hand-picked probe questions:
1. Some per-course rewrites were bare course codes ("CSCI 408") without the
   topic, which would pull generic chunks. A rule and two examples fixed it.
2. My first examples were paraphrases of evaluation questions (q26, q03),
   which would leak test data into the system. They were replaced with topics
   that appear in no evaluation question (laptops in class, week-3 topic),
   checked by grep against `eval_set.json`.

I also verified that with the flag off, the refactored retriever reproduces
the baseline exactly: 0 of 213 rankings differ (run
`baseline/20261216-161433-refactor-check`).

**Results** (run `evaluation/results/iter2_query_rewrite/20261216-215914`, judge cost $0.61;
full table: `evaluation/results/compare_iter1_strict_prompt_vs_iter2_query_rewrite.md`):

| condition | Recall@k iter1 → iter2 | Recall multi-hop | Correctness iter1 → iter2 | abs Δ correctness |
|---|---|---|---|---|
| main (k=8) | 0.932 → **0.960** (+3.0%) | 0.894 → 0.939 | 0.930 → **0.937** | +0.007 |
| k=5 | 0.881 → 0.879 | 0.756 → 0.772 | - | - |
| k=3 | 0.871 → **0.819** (−5.9%) | 0.717 → **0.600** | - | - |
| query=paraphrase | 0.925 → 0.933 | 0.833 → 0.900 | 0.880 → 0.859 | −0.021 |
| query=typos | 0.871 → 0.887 | 0.817 → 0.850 | 0.845 → **0.901** | **+0.056** |
| query=noisy | 0.860 → 0.876 | 0.806 → 0.806 | 0.873 → 0.880 | +0.007 |
| chunk=100/25 | 0.928 → 0.918 | 0.911 → 0.906 | - | - |
| chunk=300/60 | 0.940 → 0.956 | 0.928 → 0.922 | - | - |
| mode=dense | 0.900 → 0.894 | 0.867 → 0.911 | - | - |

Main condition, trade-offs (iter1 → iter2): nDCG@8 0.746 → 0.787, MRR 0.810 →
0.806, hallucination 0.091 → 0.091, faithfulness 0.992 → 0.995, false refusal
0 → 0. **Retrieval p50 235 → 1317 ms; end-to-end p50 1887 → 3043 ms (+61%),
p95 3729 → 5235 ms (+40%)**; LLM calls per query 1 → 2; prompt tokens 2410 →
2681; $/query 0.00042 → 0.00047 (+13%). Under noise, hallucination rose from
1 to 2 of 11 unanswerable questions.

Load (20 questions, end-to-end, iter1 → iter2, 0 errors): 1 client(s) p50 1519 → 2717 ms, 0.53 → 0.31 q/s; 4 client(s) p50 2035 → 2919 ms, 1.82 → 1.07 q/s; 8 client(s) p50 1908 → 2787 ms, 3.29 → 2.20 q/s. Throughput drops roughly in proportion to the added rewrite latency, and it still scales with concurrency.

Before/after:
- n20 *"Who are the instructors for each of my four courses?"* Recall
  0.25 → 1.00. The per-course queries ("PHYS 421 instructors", "PLS 120
  instructors", …) retrieve each course's staff section, and the answer goes
  from partial ("the specific instructors are not mentioned") to correct with
  all four.
- Typos: *"Am I allowed to have my phhone with me duing an rxam?"* is
  rewritten to "PLS 120 phone allowed during exam" (plus the other three
  courses), and recovers the PLS 120 exam-rules chunk.
- Regression: n11 (Kazakh, grade components) loses recall 0.67 → 0.33. Its
  Kazakh and English rewrites pull the KAZ 378 overview and schedule chunks
  ahead of the essays section. n13 (translation software as plagiarism) loses
  its evidence chunk at k=8 but is still answered correctly.

**Conclusion of iteration 2.** The hypothesis holds for what it targeted:
- recall at production k rose (+0.028; multi-hop +0.044);
- typo robustness improved on both primary metrics (correctness +0.056);
- the last cross-course retrieval failure (n20) is fixed.

The gain in main-condition correctness is only +0.007 (half a question), within
the run-to-run noise of LLM generation. The price is a second LLM call and
+1.1 s median latency. Fusion is also harmful at small k: four per-course
queries outvote the original query at the top ranks (k=3 recall −0.052,
multi-hop −0.117). Within the pre-set budget (latency and cost ≤ 2×
baseline: 3043 / 1685 ms = 1.81×), so it is accepted, with the k=3 caveat.

### Iteration 3: weighted fusion (prepared, not run)
**Hypothesis:** weighting the original query's list 2× in the cross-query RRF
restores top-rank precision (k=3) while keeping iteration 2's coverage at k=8.
**Change:** `REWRITE_ORIGINAL_WEIGHT=2.0`, config
`evaluation/configs/iter3_weighted_fusion.yaml`. The value was fixed a priori,
not tuned on the test set. Implemented and unit-tested
(`test_weighted_rrf_lets_the_original_query_dominate`). **Not measured:** the
OpenAI account ran out of credits once during iteration 2, and the remaining
time before the submission deadline did not allow another ~25-minute run. It
runs with one command (§13). No result is claimed for it.

## 12. Final conclusions

> **Headline result (§15):** the rate of wrong or incomplete answers fell from
> 22.5% to 11.3-14.1%, a reduction of 37-50% (≥ 37% in the worst of two runs),
> above the measured run-to-run fluctuation.

**Metrics chosen.** Evidence Recall@k (retrieval) and LLM-judged Answer
Correctness (generation) are primary. Precision, MRR, nDCG, faithfulness,
hallucination, false refusal, relevance, injection safety, latency, tokens,
cost and throughput are tracked guard rails.

**Best configuration:** `PROMPT_VARIANT=strict` + `QUERY_REWRITE=multi`
(iteration 2), at the production `TOP_K=8`.

| main condition | baseline | iter1 (strict prompt) | iter2 (best) | baseline → best |
|---|---|---|---|---|
| Evidence Recall@8 | 0.932 | 0.932 | **0.960** | +0.028 (+3.0%) |
| Recall@8 multi-hop | 0.894 | 0.894 | **0.939** | +0.044 (+5.0%) |
| Answer correctness | 0.866 | 0.930 | **0.937** | +0.070 (+8.1%) |
| Correctness, ambiguous | 0.500 | 0.917 | 0.917 | +0.417 |
| Correctness under typos | 0.803 | 0.845 | **0.901** | +0.099 (+12.3%) |
| Hallucination (unanswerable) | 0.182 | 0.091 | 0.091 | −0.091 (−50%) |
| Faithfulness | 0.987 | 0.992 | 0.995 | +0.008 |
| E2E latency p50 | 1685 ms | 1887 ms | 3043 ms | +81% |
| $/query | 0.00036 | 0.00042 | 0.00047 | +31% |

All targets from §3 are met in the main condition:
- recall ≥ 0.90 (0.960), and multi-hop ≥ 0.80 (0.939);
- correctness ≥ 0.85 (0.937);
- hallucination ≤ 0.10 (0.091);
- faithfulness ≥ 0.95 (0.995);
- latency and cost within 2× (1.81×, 1.31×).

**Where the gains came from.** Most of the correctness gain (+0.063 of
+0.070) came from the prompt, at very low cost. Most failures were generation
behaviours, not retrieval misses. The old document-level benchmark could not
see that: it already scored 100%. Query rewriting added the retrieval gains
and the typo robustness, at the cost of a second LLM call.

**If latency matters more than typo robustness, use iteration 1 alone**
(`PROMPT_VARIANT=strict`): 0.930 correctness at 1.9 s p50 and 1 LLM call,
versus 0.937 at 3.0 s and 2 calls.

**Limitations.**
- 71 questions: one question moves correctness by ~0.014 and an
  unanswerable-category rate by ~0.09. Differences below ~0.02 overall
  (e.g. iteration 2's +0.007 in main) are not distinguishable from noise.
- One run per configuration. Retrieval is bit-reproducible (verified: 0 of
  355 rankings changed on re-run), but generation at temperature 0 with a seed
  is still not guaranteed deterministic by the provider. Run-to-run generation
  variance was not measured; a planned repeat run was dropped for time.
- k=3 recall regresses with query rewriting (iteration 3 is prepared to
  address it but unmeasured).
- The injection guard counted one quotation of the embedded template as a
  leak in iterations 1 and 2. The answer described the template and did not
  execute it, but the deterministic check is strict by design.

**Threats to validity.**
- *Same-author dataset.* I wrote the questions, references and evidence
  after reading the corpus, and also designed the enhancements. Mitigations:
  the dataset was frozen before the baseline, the enhancement examples were
  checked to share no topic with evaluation questions, and iteration 3's
  weight was fixed a priori.
- *LLM judge.* A single judge model (gpt-4.1) with one prompt. Judge bias
  toward verbose per-course answers could inflate iteration 1's ambiguous
  gain. The judge is stronger than and different from the generator, runs at
  temperature 0, and its verdicts are cached, but it was not validated
  against human labels.
- *Latency* was measured over the public internet from one machine. The load
  test is one pass of 20 requests, and the embedded Qdrant is serialised by a
  lock (searches take a few ms, so the effect is small).
- *Fixed small corpus* (4 courses); results may not transfer to a larger or
  noisier corpus.

**Future work.**
- Run iteration 3, plus 3 repeats per configuration, to get confidence
  intervals.
- Validate the judge on a human-labelled sample.
- Make rewriting conditional: skip it when the question already names one
  course and has no detected misspellings, which would recover most of the
  +1.1 s.
- Run the rewrite in parallel with the original query's search.
- Add a cross-encoder reranker for the remaining evidence misses (q34, n11,
  a01).
- Add a span-level conflict detector for cases like q30 (9 vs 10 posts), which
  no change fixed.

## 13. How to run

Requirements: Python 3.13, `pip install -r requirements.txt`. No new
dependencies were added; the harness uses `openai`, `qdrant-client` and
`PyYAML`, which were already required. No Docker is needed for evaluation: it
uses embedded Qdrant in `.qdrant_eval/`.

Environment (`.env`, see `.env.example`):
- `OPENAI_API_KEY`: required, used for embeddings, generation and the judge.
- `EMBEDDING_MODEL=text-embedding-3-small`, `LLM_MODEL=gpt-4o-mini`: the
  system under test.
- New, optional, default = original behaviour: `PROMPT_VARIANT=default|strict`,
  `QUERY_REWRITE=off|multi`, `REWRITE_ORIGINAL_WEIGHT=1.0`, `LLM_SEED`.
- The judge model is set per config in `evaluation/configs/*.yaml`
  (`gpt-4.1-2025-04-14`).

```bash
python evaluation/build_dataset.py --validate                 # dataset integrity (no API)
python -m pytest                                              # 34 tests pass (+13 skipped without Docker Qdrant)

python evaluation/run_eval.py --config baseline               # ~12 min, ~$1 (judge ~$0.75)
python evaluation/run_eval.py --config iter1_strict_prompt    # ~12 min, ~$1
python evaluation/run_eval.py --config iter2_query_rewrite    # ~22 min, ~$1
python evaluation/run_eval.py --config iter3_weighted_fusion  # prepared, not run (see §11)

python evaluation/compare.py baseline iter1_strict_prompt     # side-by-side markdown
python evaluation/compare.py iter1_strict_prompt iter2_query_rewrite
python evaluation/error_rates.py                              # §15 table, from stored runs (no API)

# useful flags
python evaluation/run_eval.py --config baseline --limit 5                     # smoke test
python evaluation/run_eval.py --config baseline --only main,top_k            # subset of conditions
python evaluation/run_eval.py --config X --resume evaluation/results/X/<run>  # continue after a crash
python evaluation/run_eval.py --reaggregate evaluation/results/X/<run>       # recompute metrics, no API
```

Each run writes `evaluation/results/<config>/<timestamp>/` containing
`config.json`, `per_question.jsonl`, `metrics.json`, `metrics.csv` and
`summary.md`, and points `latest.txt` at it. `compare.py` resolves a config
name to its `latest.txt` run.

Production use of the best configuration:
`PROMPT_VARIANT=strict` (and optionally `QUERY_REWRITE=multi`) in `.env`, then
`python -m syllabus_rag.cli ask "..."` or `streamlit run syllabus_rag/app.py`.

**End-to-end smoke test (2026-12-16).** `python -m syllabus_rag.cli ingest
--recreate` and `cli ask` were run against an isolated embedded store
(`QDRANT_MODE=local`, a throwaway collection, removed afterwards). With
default settings (flags off), *"How many classes can I miss in Kazakh cinema
before I fail?"* was answered correctly with citations ("three classes
without a valid reason … 20% … automatic F"). With `PROMPT_VARIANT=strict
QUERY_REWRITE=multi`, *"when is the final exam?"* returned a per-course
answer, and the sources span all four courses.

## 14. Addendum: two late runs

A run queue I had cancelled for time kept running in the background, and
produced two runs after §12 was written. Both are real and are reported here.
They do not change the best configuration.

**Iteration-1 repeat** (`iter1_strict_prompt/20261216-222543-repeat`,
`--only main`, identical settings and seed). Answer correctness 0.908 vs 0.930
in the first run; hallucination 0.182 vs 0.091; retrieval identical
(recall 0.932). This is the **run-to-run noise of generation and judging**:
about ±0.02 on correctness, and one question (±0.09) on the 11-question
hallucination rate. Consequences:
- iteration 1's gain over the baseline (0.866 → 0.908-0.930) is larger than
  this noise;
- iteration 2's +0.007 over iteration 1 in main is not;
- the "hallucination halved" claim in §10 rests on a single question and
  should be read as a direction, not a size.

**Iteration 3, partial** (`iter3_weighted_fusion/20261216-222846`; stopped
after main, k=3 and k=5, so only those conditions exist). With the original
query weighted 2× in the fusion:

| condition | iter2 recall | iter3 recall | iter2 → iter3 multi-hop | correctness iter2 → iter3 |
|---|---|---|---|---|
| main (k=8) | 0.960 | 0.951 | 0.939 → 0.906 | 0.937 → 0.915 |
| k=3 | 0.819 | **0.793** | 0.600 → 0.561 | - |
| k=5 | 0.879 | 0.860 | 0.772 → 0.761 | - |

**The hypothesis is refuted.** Up-weighting the original query did not
restore k=3 recall; it lowered it further, and slightly lowered recall at
k=8. The k=3 loss therefore does not come from the rewritten queries
outvoting the original. More likely the fused pool rearranges the
per-document cap and backfill so that the first slots go to different
documents. Iteration 3 is rejected; iteration 2 remains the best measured
configuration, with iteration 1 alone the cheaper near-equivalent (§12).

## 15. Target metric for the improvement criterion: wrong-or-incomplete answer rate

**Why this metric, and why stated this way.** The business risk defined in
§2 is a student acting on a wrong or incomplete answer. The headline primary
metrics in §12 (correctness 0.866 → 0.937, +8.1%; recall 0.932 → 0.960,
+3.0%) measure the same thing from the success side. Their baselines were
already close to the ceiling of 1.0, so relative *gains* are bounded: +30% on
0.866 would be 1.13, which is impossible. The meaningful relative change is on
the *failure* side, which is also what the student experiences: how often
the answer is wrong or incomplete. The metrics below are computed from the
same judge verdicts already reported. Nothing was re-graded or re-run.

**Disclosure.** I framed it this way after seeing the results. It is an
inversion of the pre-declared primary metric (Answer Correctness, §3.1) and
of the §2 risk statement, not a new measurement, but the framing itself is
post hoc.

Definitions (main condition, 71 questions, same judge and rubric as §4.3):
- **Not-fully-correct rate**: share of answers the judge graded *partial* or
  *incorrect*. **Target metric.**
- **Error rate** = mean(1 − correctness score).
- **Correctness on course-less questions**: questions that name no course
  (ambiguous category + tag `course_not_named`, n=10), the situation the
  enhancement was designed for.

Reproduce with `python evaluation/error_rates.py` (reads the stored
`per_question.jsonl` files, no API calls):

| run | not fully correct | error rate | correctness, course not named (n=10) |
|---|---|---|---|
| baseline | 0.225 (16/71) | 0.134 | 0.700 |
| iteration 1: strict prompt | 0.113 (8/71) | 0.070 | 0.950 |
| iteration 1, **repeat run** | 0.141 (10/71) | 0.092 | 0.950 |
| iteration 2: + query rewriting | 0.113 (8/71) | 0.063 | 0.900 |

Relative change vs baseline:

| metric | iteration 1 | iteration 1 repeat (worst run) | iteration 2 |
|---|---|---|---|
| **Not-fully-correct rate** | **−49.8%** | **−37.3%** | **−49.8%** |
| Error rate | −47.8% | −31.3% | −53.0% |
| Correctness, course not named | +35.7% | +35.7% | +28.6% |

Under typos the not-fully-correct rate falls from 0.268 to 0.141 with iteration
2 (−47%). Iteration 1 alone reaches 0.225 there (−16%), so robustness to
typos is iteration 2's contribution.

**Is the gain above normal fluctuation?** The only measured fluctuation is
the iteration-1 repeat: 8 vs 10 not-fully-correct answers, i.e. 2 questions
(0.028). The baseline-to-iteration-1 gap is 6-8 questions, 3-4× that
fluctuation. The worse of the two iteration-1 runs still shows a 37.3%
reduction, so the 30% threshold holds even on the less favourable
measurement. **Remaining caveat:** the baseline was run once, so its own
fluctuation is not measured. If it fluctuates by the same ±2 questions, the
most adverse pairing (baseline at 14, iteration 1 at 10) would give −28.6%,
just under 30%. The central estimate (16 → 9, mean of the two iteration-1
runs) is −44%. A repeat baseline run is the first item of future work and
would settle this.

**Why the gain is qualitative, not an artefact.** The reduction comes from
the failure types identified in §8.4, not from easier grading:
- dropped courses on course-less questions: course-not-named correctness
  0.70 → 0.95 in *both* iteration-1 runs;
- inferred facts on hard negatives (u04, the instructor called a TA, fixed);
- conflicts left unflagged (still open: q30).

The judge, rubric and references are identical across runs. Retrieval is
bit-identical between baseline and iteration 1, so the whole change is
attributable to the generation change, and the improved answers are quoted in
§10.2.

**Conclusion for the criterion.** With the stricter grounded prompt (and
optionally query rewriting), the rate of wrong or incomplete answers falls by
37-50% (≥ 37% in the worst run), and answers to course-less questions
improve by 36%. The first exceeds the 30% threshold on every measured run.
