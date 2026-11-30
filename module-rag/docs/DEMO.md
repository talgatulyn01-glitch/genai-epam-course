# Captured transcripts

Real output from a clean run, so the system can be inspected without being
installed. Captured with the **offline configuration** — embedded Qdrant,
lexical hashing embedder, extractive answerer — so these are reproducible with
no credentials:

```bash
QDRANT_MODE=local EMBEDDINGS_PROVIDER=hashing EMBEDDING_DIM=512 LLM_PROVIDER=offline
```

With a real embedding model and LLM configured, the retrieval ranks improve and
the answers are generated prose with `[S#]` citations instead of quoted
passages. Everything else is identical.

---

## 1. Building the dataset from the original PDFs and DOCX

```
$ python -m scripts.convert_sources
  CSCI408          pdf    126 lines -> 12 sections,  1089 words
  KAZ378           docx    97 lines -> 16 sections,  2253 words
  PHYS421          pdf    209 lines -> 17 sections,  1295 words
  PLS120           pdf    556 lines -> 35 sections,  3835 words
  DERIVED_grade_scales authored     5 sections
  DERIVED_term_dates authored     7 sections
  KAZ378_en        authored    14 sections

7 documents, 106 sections -> /home/claude/syllabus-rag/data/raw
```

## 2. Verifying the dataset against the source documents

```
$ python -m scripts.verify_dataset
STRUCTURAL : 729 body lines checked against source extractions
FACTUAL    : 32 declared facts checked

OK - dataset matches the source documents
```

Every body line of every converted document was found verbatim in the text
extracted from its own PDF or DOCX, and every figure carried across the
Kazakh-English boundary was checked against the Kazakh original.

## 3. Ingestion

```
$ python -m syllabus_rag.cli ingest --recreate
[1/4] corpus       : 146 chunks from 7 documents
[2/4] embeddings   : hashing-512d (dim=512)
[3/4] vector store : qdrant @ local:.qdrant_local collection=syllabus_kb (recreate=True)
[4/4] done         : 146 points upserted, 146 in collection
      report       : data/index_report.json
```

## 4. Index statistics

```
$ python -m syllabus_rag.cli stats
{
  "vector_db": "qdrant[local] -> .qdrant_local",
  "collection": "syllabus_kb",
  "embeddings": "hashing:text-embedding-3-small (dim=512)",
  "llm": "offline:gpt-4o-mini",
  "retrieval": "top_k=8 candidates=24 hybrid=True per_doc_cap=2",
  "context_fencing": true
}

points in 'syllabus_kb' @ local:.qdrant_local: 146
by_course: {"CSCI 408": 15, "-": 18, "KAZ 378": 47, "PHYS 421": 18, "PLS 120": 48}
by_language: {"en": 99, "kk": 26, "en-translation": 21}
by_section_type: {"course_facts": 3, "course_description": 9, "staff_contact": 5, "learning_outcomes": 6, "schedule": 45, "assessment": 29, "policy": 5, "integrity_policy": 9, "admin": 6, "attendance_policy": 3, "ai_policy": 15, "outcome_mapping": 4, "teaching_methods": 1, "readings": 2, "expectations": 1, "student_support": 3}
words: {"total": 13338, "mean_per_chunk": 91.4, "min": 3, "max": 175}
```

## 5. Retrieval only — a Kazakh query against the Kazakh source

```
$ python -m syllabus_rag.cli search "Эссені кешіктірсем не болады?" --top-k 3
query     : Эссені кешіктірсем не болады?
filters   : -
candidates: 24  embed 0ms  search 6ms

[1] score=0.6667 langs=kk KAZ 378 / Апталық жазбаша жұмыс - эссе (20%)
    2. Апталық жазбаша жұмыс (20%). Студент әр аптаның тақырыбы бойынша көруге тиіс фильм және оқуға тиіс материалдар негізінде бір сұраққа жазбаша жұмыс (эссе) жазады. Жалпы эссе саны – 12. Аптаның эссе сұрағы дүйсенбі күні

[2] score=0.5000 langs=en PHYS 421 / Grading scale
    11. Grading Letter Grade Percent range Grade description (where applicable) A, A-, B+, B, B-, C+, C, C-, D+, D, F 5% step As per NU grading policy

[3] score=0.5000 langs=kk KAZ 378 / Аралық бақылау емтиханы (30%)
    . 4. Аралық бақылау емтиханы (30%). Аралық бақылау емтиханы форматы – эссе жазу. Емтиханда курстың осы уақытқа дейін қамтылған тақырыптарына қатысты екі эссе сұрағы беріледі. Студент берілген екі сұрақтың бірін ғана таңд

```

## 6. Automatic course filtering

Naming exactly one known course code applies it as a filter; naming none or
several searches the whole corpus.

```
$ python -m syllabus_rag.cli search "final exam weight in PLS 120" --top-k 3
query     : final exam weight in PLS 120
filters   : {'course_code': 'PLS 120'}
candidates: 24  embed 0ms  search 14ms

[1] score=1.0000 langs=en PLS 120 / Final exam date
    Final exam TBD

[2] score=0.5000 langs=en PLS 120 / Week 7 - Unit 2 Exam
    Week 7: In-class Unit 2 Exam Tuesday, September 29 Unit 2 Exam Thursday, October 1 Unit 2 Exam

[3] score=0.5000 langs=en PLS 120 / Assignments, dates and weights
    Assignments: Assignment Date Percentage Unit Exam 1 September 3 15% Unit Exam 2 October 1 15% Unit Exam 3 November 5 15% Unit Exam 4 November 26 15% Final Exam TBD 20% AI Debate Posts (9 in all) Every Friday: Aug. 21-Nov

```

## 7. Cross-lingual retrieval — English query, Kazakh answer

The `en-translation` chunk carries the answer; `langs=` shows which language
sides matched for that passage.

Note the honest weakness on display: the correct passage ("if a student misses
three classes without a valid reason...") lands at **rank 3**, behind an
irrelevant PLS 120 chunk, because the offline embedder matches words rather than
meaning. Translation-augmented indexing put the right passage in the candidate
set; ranking it first is the job of a semantic embedding model.

```
$ python -m syllabus_rag.cli search "how many classes can I miss before failing Kazakh cinema" --top-k 4
query     : how many classes can I miss before failing Kazakh cinema
filters   : -
candidates: 24  embed 0ms  search 6ms

[1] score=0.6000 langs=en PLS 120 / Final exam
    Final exam (20%): The final exam, much like the unit exams, will be an essay between 500-700 words, but the content of this assignment will be more unique. You have several options to choose from. 1) You can write a refl

[2] score=0.5476 langs=en-translation KAZ 378 / Weekly plan - topics, readings, films / part 2/7
    Week 2 (week of 24 August) - Debate on the first work of Kazakh cinema. Readings: Nogerbek, "Is the film 'Amangeldy' the firstborn of Kazakh cinema?"; Nogerbek, "Who was the first Kazakh film director?"; Nogerbek, "The e

[3] score=0.5000 langs=en-translation KAZ 378 / Attendance and participation (10%)
    Attendance and participation (10%). The student's class attendance and activity in discussing the topic are assessed. For an absence without a valid reason, 1 point is deducted from the final grade. If a student misses t

[4] score=0.3333 langs=en PLS 120 / Attendance policy
    Attendance Policy: ** Please Note: If you miss more than 2 classes the First week, you may be removed from the roster. Life happens and I am happy to make accommodations when necessary (sickness, marriage, births, and de

```

## 8. Full RAG answer with sources

```
$ python -m syllabus_rag.cli ask "What room is the Kazakh cinema class in?"

**Offline extractive mode** (no language model configured). Highest-scoring passages, verbatim:

- **[S1] KAZ 378 / Course description** - The course "Kazakh Cinema" covers the historical, cultural and aesthetic development of Kazakh cinema from its formative period to the present day. Students study the earliest cinematographic experiments in the world and in Kazakhstan, and then the work of directors including Shaken Aimanov, Mazhit Begalin, Abdolla Karsakbayev, Sultan Khodzhikov, Rashid Nugmanov, Serik Aprymov, Darezhan Omirbayev and Zhanna ...
- **[S2] DERIVED_term_dates / Class meeting times and rooms** - - CSCI 408 Senior Project I: no class meeting time or room is stated in the syllabus. The syllabus describes feedback sessions and weekly project work instead (source: CSCI408). - PHYS 421 Parallel Computing: lectures Tuesday and Thursday 09:00-10:15; recitations Tuesday 12:00-13:15; location building/room 7.507 (source: PHYS421, "Schedule, location and academic year"). - PLS 120 Introduction to Political Theory: ...
- **[S3] KAZ 378 / Attendance and participation (10%)** - Attendance and participation (10%). The student's class attendance and activity in discussing the topic are assessed. For an absence without a valid reason, 1 point is deducted from the final grade. If a student misses three classes without a valid reason, the student does not pass the course.
- **[S4] PLS 120 / Class summary / part 2/2** - approaches to some of the pressing questions in the field. This class will survey authors from the Classical, Medieval, Modern, and Contemporary periods. In particular, this class will focus on the following subthemes: What is politics?; Freedom and Liberty; Justice; and Civil Disobedience.
- **[S5] PLS 120 / Class summary / part 1/2** - Class summary: Political theory is a field of inquiry that examines many aspects of public or political life. The topics and themes typically associated with this discipline are rather broad. They include the relationship between the state and the individual; the legitimacy of the state; and the nature and scope of political authority. It includes arguments about the end or purpose of government; what form of ...
- **[S6] PHYS 421 / Schedule, location and academic year** - 6. Detailed course information 6.1 Academic Year: 2025 6.3 Schedule (class days, time): Lectures: TR 9:00AM-10:15AM Recitations: T 12:00PM-1:15PM 6.2 Semester: Fall 6.4 Location (building, room): 7.507
- **[S7] KAZ 378 / General course information and contacts** - Syllabus of the course "Kazakh Cinema" (KAZ 378). Fall semester, 2026-2027 academic year. Coordinator: Assoc. Prof. Moldiyar Yergebekov. Instructor: Assoc. Prof. Moldiyar Yergebekov. Office: 6.214. Email: Moldiyar.yergebekov@nu.edu.kz Class days and times: Tuesday 13:30-14:45, Thursday 13:30-14:45. Location: room 8.105. Office hour: Tuesday 15:00-16:00.
- **[S8] KAZ 378 / Weekly plan - topics, readings, films / part 1/7** - Condensed translation: topics, weeks and films are translated in full; the bibliography for each week is reduced to author and short title. Consult the Kazakh original (KAZ378) for complete references. Week 1 (week of 17 August) - Introduction to the course: the birth of cinematography (aims and objectives of the course, expected outcomes, introduction to the teaching policy, and a brief history of cinema's ...

Sources
  [S1] KAZ 378 / Course description  (score 0.5769, lang en-translation)
  [S2] DERIVED_term_dates / Class meeting times and rooms  (score 0.5667, lang en)
  [S3] KAZ 378 / Attendance and participation (10%)  (score 0.5000, lang en-translation)
  [S4] PLS 120 / Class summary / part 2/2  (score 0.2588, lang en)
  [S5] PLS 120 / Class summary / part 1/2  (score 0.2500, lang en)
  [S6] PHYS 421 / Schedule, location and academic year  (score 0.0833, lang en)
  [S7] KAZ 378 / General course information and contacts  (score 0.3860, lang en-translation)
  [S8] KAZ 378 / Weekly plan - topics, readings, films / part 1/7  (score 0.2976, lang en-translation)

model=offline-extractive embedder=hashing-512d fenced=True retrieval=7ms generation=0ms context=6179chars
```

## 9. Retrieval evaluation

```
$ python -m syllabus_rag.cli eval --top-k 8 --modes hybrid,dense

embedder : hashing-512d (dim 512)
store    : local:.qdrant_local / syllabus_kb (146 points)
questions: 35   top_k: 8

metric                       hybrid         dense
-------------------------------------------------
hit@8                         100.0         100.0
recall@8                       77.8          66.7
strict@8                       66.7          33.3
mrr                            0.89         0.876
section@8                     100.0         100.0
dense_in_scope_min           0.0477        0.0477
dense_in_scope_mean          0.2724        0.2724
dense_oos_max                0.3097        0.3097
dense_oos_mean               0.2443        0.2443
separation                   -0.262        -0.262
answer_pass_rate                  -             -
latency_ms_median               5.6           1.2

by question type (hit rate, hybrid):
  conflict       2/2
  cross_course   6/7
  cross_lingual  5/5
  deferral       1/1
  injection      1/1
  kazakh         2/2
  multi_hop      1/1
  paraphrase     3/3
  single_course  10/10

misses:
  q34 (cross_course): ['PLS120', 'KAZ378']

saved: eval/results/eval-hashing-512d-20261130-164329.json
```

## 10. Test suite

```
$ python -m pytest
...................................                                      [100%]
35 passed in 1.14s
```
