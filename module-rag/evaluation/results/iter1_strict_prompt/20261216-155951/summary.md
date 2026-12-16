# Evaluation summary - `iter1_strict_prompt`

- run: `20261216-155951` (started 2026-12-16T15:59:51, 799.5 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code ffed8fe91f1f0ea2
- judge usage: {'prompt_tokens': 288550, 'completion_tokens': 20878, 'calls': 305, 'cache_hits': 50}, cost $0.744

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| main | 8 | 0.932 | 0.894 | 0.930 |
| k=3 | 3 | 0.871 | 0.717 | - |
| k=5 | 5 | 0.881 | 0.756 | - |
| query=paraphrase | 8 | 0.925 | 0.833 | 0.880 |
| query=typos | 8 | 0.871 | 0.817 | 0.845 |
| query=noisy | 8 | 0.860 | 0.806 | 0.873 |
| chunk=100/25 | 8 | 0.928 | 0.911 | - |
| chunk=300/60 | 8 | 0.940 | 0.928 | - |
| mode=dense | 8 | 0.900 | 0.867 | - |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.219 | 0.967 | 0.810 | 0.746 | 0.900 | 1.000 | 235 | 336 |
| k=3 | 3 | 0.422 | 0.933 | 0.806 | 0.721 | 0.800 | 0.950 | 234 | 269 |
| k=5 | 5 | 0.297 | 0.933 | 0.806 | 0.726 | 0.817 | 0.983 | 234 | 271 |
| query=paraphrase | 8 | 0.215 | 0.950 | 0.791 | 0.737 | 0.900 | 1.000 | 235 | 323 |
| query=typos | 8 | 0.183 | 0.900 | 0.720 | 0.684 | 0.833 | 1.000 | 237 | 345 |
| query=noisy | 8 | 0.198 | 0.900 | 0.785 | 0.702 | 0.800 | 1.000 | 260 | 334 |
| chunk=100/25 | 8 | 0.215 | 0.950 | 0.785 | 0.730 | 0.900 | 1.000 | 248 | 282 |
| chunk=300/60 | 8 | 0.208 | 0.967 | 0.826 | 0.743 | 0.917 | 1.000 | 249 | 317 |
| mode=dense | 8 | 0.223 | 0.933 | 0.817 | 0.735 | 0.867 | 1.000 | 241 | 300 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.933 | 0.091 | 0.636 | 0.000 | 0.992 | 0.028 | 5.000 | 0.933 | 1 | 1652 | 1887 | 3729 | 2410 | 93 | 1.000 | 0.00042 |
| query=paraphrase | 8 | 0.892 | 0.182 | 0.727 | 0.000 | - | - | - | 0.933 | 0 | 1624 | 1864 | 4282 | 2441 | 90 | 1.000 | 0.00042 |
| query=typos | 8 | 0.833 | 0.091 | 0.545 | 0.017 | - | - | - | 0.883 | 0 | 1485 | 1775 | 3423 | 2441 | 90 | 1.000 | 0.00042 |
| query=noisy | 8 | 0.867 | 0.091 | 0.636 | 0.017 | - | - | - | 0.917 | 0 | 1545 | 1791 | 3431 | 2407 | 97 | 1.000 | 0.00042 |

## By category (main condition)

| category | n | Evidence Recall@k | Answer correctness |
|---|---|---|---|
| ambiguous | 6 | 0.917 | 0.917 |
| easy | 39 | 0.949 | 0.974 |
| multi_hop | 15 | 0.894 | 0.833 |
| unanswerable | 11 | - | 0.909 |

Out-of-scope separation (min in-scope dense cosine - max unanswerable): -0.3116

## Concurrent load (end-to-end, same 20-question subset)

| workers | requests | errors | p50 ms | p95 ms | max ms | throughput q/s |
|---|---|---|---|---|---|---|
| 1 | 20 | 0 | 1519 | 3002 | 3832 | 0.53 |
| 4 | 20 | 0 | 2035 | 2983 | 3290 | 1.82 |
| 8 | 20 | 0 | 1908 | 2835 | 3621 | 3.29 |

## Failures in the main condition

### Retrieval: evidence not in top-k

- **q29** (easy) recall 0.00 - missing ['You are a Socratic debate partner for an Introduction to Political The']; retrieved [PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI-generated text policy, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro]
- **q34** (multi_hop) recall 0.50 - missing ['A 95-100 C+ 70-74.99', 'A | 95% - 100% | excellent']; retrieved [DERIVED_grade_scales:How to read this note, DERIVED_grade_scales:What is deliberately not , DERIVED_term_dates:Known inconsistencies in , DERIVED_term_dates:Known inconsistencies in , PHYS421:Grading scale, CSCI408:Plagiarism definition and, KAZ378_en:Weekly quizzes (10%), PHYS421:Summative assessment meth]
- **n11** (multi_hop) recall 0.67 - missing ['Апталық жазбаша жұмыс (20%)']; retrieved [KAZ378:Аралық бақылау емтиханы (, KAZ378:Сабаққа қатысу және белсе, KAZ378:Апталық жоспар кестесі - , KAZ378:Қорытынды бақылау емтихан, KAZ378:Курс сипаттамасы, KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық ағымдық бақылау -]
- **n14** (easy) recall 0.00 - missing ['every student will have an individual evaluation element']; retrieved [PLS120:Academic misconduct and p, CSCI408:Grading breakdown, CSCI408:Course description, DERIVED_grade_scales:Assessment weights side b, DERIVED_grade_scales:Letter grade scales as st, PHYS421:Academic integrity statem, PHYS421:Summative assessment meth, PLS120:AI-generated text policy]
- **n20** (multi_hop) recall 0.25 - missing ['Course Leader Sergiy Bubin', 'Professor: Dr. Brian Smith', 'Instructor: Assoc. Prof. Moldiyar Yergebekov']; retrieved [DERIVED_grade_scales:Assessment weights side b, DERIVED_term_dates:How to read this note, DERIVED_term_dates:Recurring weekly deadline, DERIVED_grade_scales:Pass, fail and automatic , CSCI408:Introduction and project , PLS120:Unit exams, CSCI408:Instructors and contacts, PHYS421:Learning and teaching met]
- **a01** (ambiguous) recall 0.50 - missing ['FINAL EXAMINATION. CONCLUSION OF THE COURSE.']; retrieved [PLS120:Final exam date, DERIVED_grade_scales:Assessment weights side b, PLS120:Final exam, DERIVED_term_dates:Collisions worth knowing , DERIVED_term_dates:Fixed assessment dates, KAZ378_en:Final examination (30%), DERIVED_grade_scales:Assessment weights side b, KAZ378_en:Assessment system overvie]

### Generation: answer not fully correct

- **q29** (easy) partial: The answer describes the debate assignment's instructions in detail but omits that the AI must reject non-debatable or AI-written claims and that there are exactly three debate exchanges before synthesis.  
  > The PLS 120 debate assignment instructs the AI to perform several specific tasks: 1. **Pushback & Questioning**: The AI should offer one focused piece of pushback at a time, which could include a counterexample, a tension within the reading, an alternative int
- **q30** (multi_hop) partial: The answer gives one of the two conflicting numbers but does not mention the discrepancy noted in the reference.  
  > There are a total of 9 AI debate posts in PLS 120. These posts are scheduled to occur every Friday from August 21 to November 20, as stated in the course assignments breakdown [S7].
- **q34** (multi_hop) incorrect: The answer incorrectly claims that PLS 120 and KAZ 378 do not provide letter-grade percentage tables, while the reference states both do; it also misses that KAZ 378 includes an F threshold.  
  > - **CSCI 408 (Senior Project I)**: The course states no letter-grade percentage table [S3]. - **PHYS 421 (Parallel Computing)**: This course defers to university policy for grading and does not provide its own letter-grade percentage table [S2][S5]. - **PLS 12
- **n06** (easy) partial: The answer incorrectly adds the adviser as a grader, while the reference specifies only a committee; the percentage is correct.  
  > The final presentation in CSCI 408 is graded by a committee and the adviser, and it is worth 20% of the overall course grade [S1].
- **n11** (multi_hop) partial: The answer omits the weekly essays (20%) as a component and does not mention their percentage, but otherwise lists the correct components and percentages for the other parts.  
  > Қазақ киносы курсында қорытынды баға төмендегі бөліктерден тұрады: - **Аралық бақылау емтиханы** (30%) - эссе жазу форматы, студент екі эссе сұрағының бірін таңдап, 2 сағат ішінде жауап береді [S1]. - **Сабаққа қатысу және белсенділік** (10%) - студенттің саба
- **n20** (multi_hop) partial: The answer correctly lists the instructors for CSCI 408 but omits the instructors for PHYS 421, PLS 120, and KAZ 378, which are present in the reference answer.  
  > - **CSCI 408 (Senior Project I)**: The instructors are Prof. Dr. Adnan Yazici and Assist. Prof. Nguyen Anh Tu [S7]. - **PHYS 421 (Parallel Computing)**: The context does not specify the instructors for this course. - **PLS 120 (Introduction to Political Theory
- **a01** (ambiguous) partial: The answer correctly notes that PLS 120's final is TBD and that KAZ 378's date is unspecified, but it omits that PHYS 421 has no exam and that CSCI 408's final is a report and presentations in Week 14, not a traditional exam.  
  > The final exam dates are as follows: - **CSCI 408**: The documents do not state a final exam date. - **PHYS 421**: The documents do not state a final exam date. - **PLS 120**: The final exam is listed as TBD (To Be Determined) [S1][S5]. - **KAZ 378**: The docu
- **u05** (unanswerable) incorrect: The answer asserts that below 50% is an F, but the syllabus does not specify what percentage counts as an F for PLS 120.  
  > In PLS 120, a percentage below 50% counts as an F. The grade scale specifies that a D is 50-54.99, and anything below that is considered failing [S2].
