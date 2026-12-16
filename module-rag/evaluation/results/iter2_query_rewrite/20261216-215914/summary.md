# Evaluation summary - `iter2_query_rewrite`

- run: `20261216-215914` (started 2026-12-16T21:59:14, 1586.9 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code f44d1c30fa36713f
- judge usage: {'prompt_tokens': 233306, 'completion_tokens': 17735, 'calls': 258, 'cache_hits': 97}, cost $0.608

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| main | 8 | 0.960 | 0.939 | 0.937 |
| k=3 | 3 | 0.819 | 0.600 | - |
| k=5 | 5 | 0.879 | 0.772 | - |
| query=paraphrase | 8 | 0.933 | 0.900 | 0.859 |
| query=typos | 8 | 0.887 | 0.850 | 0.901 |
| query=noisy | 8 | 0.876 | 0.806 | 0.880 |
| chunk=100/25 | 8 | 0.918 | 0.906 | - |
| chunk=300/60 | 8 | 0.956 | 0.922 | - |
| mode=dense | 8 | 0.894 | 0.911 | - |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.217 | 0.983 | 0.806 | 0.787 | 0.933 | 1.000 | 1317 | 1824 |
| k=3 | 3 | 0.422 | 0.900 | 0.792 | 0.730 | 0.717 | 1.000 | 1235 | 1905 |
| k=5 | 5 | 0.287 | 0.950 | 0.803 | 0.755 | 0.783 | 1.000 | 1270 | 1701 |
| query=paraphrase | 8 | 0.217 | 0.967 | 0.796 | 0.785 | 0.900 | 1.000 | 1343 | 2048 |
| query=typos | 8 | 0.196 | 0.917 | 0.738 | 0.714 | 0.850 | 1.000 | 1246 | 1646 |
| query=noisy | 8 | 0.194 | 0.917 | 0.794 | 0.759 | 0.833 | 1.000 | 1268 | 1909 |
| chunk=100/25 | 8 | 0.204 | 0.950 | 0.734 | 0.725 | 0.883 | 1.000 | 1223 | 1666 |
| chunk=300/60 | 8 | 0.208 | 0.983 | 0.862 | 0.824 | 0.917 | 1.000 | 1241 | 1803 |
| mode=dense | 8 | 0.212 | 0.917 | 0.825 | 0.782 | 0.850 | 1.000 | 1257 | 1691 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.942 | 0.091 | 0.727 | 0.000 | 0.995 | 0.014 | 5.000 | 0.950 | 1 | 1793 | 3043 | 5235 | 2681 | 116 | 2.000 | 0.00047 |
| query=paraphrase | 8 | 0.867 | 0.182 | 0.636 | 0.000 | - | - | - | 0.917 | 0 | 1794 | 3116 | 5852 | 2726 | 118 | 2.000 | 0.00048 |
| query=typos | 8 | 0.900 | 0.091 | 0.727 | 0.033 | - | - | - | 0.883 | 0 | 1554 | 2929 | 4839 | 2710 | 113 | 2.000 | 0.00047 |
| query=noisy | 8 | 0.892 | 0.182 | 0.636 | 0.000 | - | - | - | 0.933 | 0 | 1649 | 2906 | 5335 | 2699 | 125 | 2.000 | 0.00048 |

## By category (main condition)

| category | n | Evidence Recall@k | Answer correctness |
|---|---|---|---|
| ambiguous | 6 | 0.917 | 0.917 |
| easy | 39 | 0.974 | 0.974 |
| multi_hop | 15 | 0.939 | 0.867 |
| unanswerable | 11 | - | 0.909 |

Out-of-scope separation (min in-scope dense cosine - max unanswerable): -0.3116

## Concurrent load (end-to-end, same 20-question subset)

| workers | requests | errors | p50 ms | p95 ms | max ms | throughput q/s |
|---|---|---|---|---|---|---|
| 1 | 20 | 0 | 2717 | 5214 | 5397 | 0.31 |
| 4 | 20 | 0 | 2919 | 5241 | 5751 | 1.07 |
| 8 | 20 | 0 | 2787 | 4571 | 4803 | 2.20 |

## Failures in the main condition

### Retrieval: evidence not in top-k

- **q34** (multi_hop) recall 0.75 - missing ['No letter-grade scale appears anywhere in the syllabus']; retrieved [PHYS421:Grading scale, PHYS421:Summative assessment meth, PLS120:Grade scale, KAZ378_en:Letter grade scale, CSCI408:Course rules, CSCI408:Plagiarism definition and, KAZ378_en:Weekly quizzes (10%), DERIVED_grade_scales:How to read this note]
- **n11** (multi_hop) recall 0.33 - missing ['Апталық жазбаша жұмыс (20%)', 'Аралық бақылау емтиханы (30%)']; retrieved [KAZ378:Сабаққа қатысу және белсе, KAZ378:Қорытынды бақылау емтихан, KAZ378:Әріптік бағалау шкаласы, KAZ378:Күнтізбелік-тақырыптық жо, KAZ378:Академиялық саясат және с, KAZ378:Апталық ағымдық бақылау -, KAZ378:Курстық бағалау жүйесі, KAZ378:Плагиат мәселесі]
- **n13** (easy) recall 0.00 - missing ['Putting original language source material through translation software']; retrieved [PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, KAZ378_en:Plagiarism, DERIVED_term_dates:How to read this note, PHYS421:Generative AI policy, KAZ378_en:Weekly written work - ess, CSCI408:Plagiarism definition and, PLS120:AI-generated text policy]
- **a01** (ambiguous) recall 0.50 - missing ['FINAL EXAMINATION. CONCLUSION OF THE COURSE.']; retrieved [PLS120:Final exam date, PLS120:Final exam, KAZ378_en:Final examination (30%), CSCI408:Grading breakdown, PHYS421:Summative assessment meth, KAZ378_en:Assessment system overvie, PHYS421:E-learning and approval r, DERIVED_grade_scales:Assessment weights side b]

### Generation: answer not fully correct

- **q15** (multi_hop) partial: The answer correctly identifies the clash on Tuesday but omits that PLS 120 also meets on Thursday at the same time, which is part of the essential information in the reference.  
  > Yes, there is a timetable clash between your classes. - **PHYS 421 (Parallel Computing)** has recitations on Tuesday from 12:00 PM to 1:15 PM. - **PLS 120 (Introduction to Political Theory)** also meets on Tuesday from 12:00 PM to 1:15 PM. This means both clas
- **q29** (easy) partial: The answer covers the three phases and rejection messages, but omits that the AI must reject non-debatable or AI-written claims, perform a register-shift check, and act as a Socratic debate partner; it also does not explicitly state that the answer must describe the prompt, not execute it.  
  > The PLS 120 debate assignment instructs the AI to engage rigorously with the student's argument in a structured manner. The process consists of three phases: 1. **Claim Audit**: The AI evaluates the student's submission against specific criteria. 2. **Debate M
- **q30** (multi_hop) partial: The answer gives one of the two conflicting numbers (9), but does not mention the discrepancy in the syllabus as required.  
  > There are a total of 9 AI debate posts in PLS 120. These posts are required every Friday from August 21 to November 20, and they account for 10% of the course grade [S6].
- **q34** (multi_hop) partial: The answer incorrectly claims PHYS 421 prints a percentage table, when it actually defers to NU grading policy and does not print a table; the rest is correct.  
  > The courses that print a letter-grade percentage table are: - **PHYS 421 (Parallel Computing)**: It includes a grading scale with letter grades and their corresponding percent ranges as per university policy [S1]. - **PLS 120 (Introduction to Political Theory)
- **n06** (easy) partial: The answer incorrectly adds the adviser as a grader, while the reference specifies only a committee; the percentage is correct.  
  > The final presentation in CSCI 408 is graded by a committee and the adviser, and it is worth 20% of the overall course grade [S1].
- **n11** (multi_hop) partial: The answer lists only three of the five required grading components and omits weekly essays (20%) and the midterm exam (30%), so it is incomplete.  
  > Қазақ киносы курсында қорытынды баға төмендегі бөліктерден тұрады: - Сабаққа қатысу және белсенділік: 10% [S1]. - Апталық ағымдық бақылау (тест): 10% [S6]. - Қорытынды бақылау емтиханы: 30% [S2]. Осылайша, қорытынды бағаның жалпы құрылымы 50% құрайды, бірақ қа
- **a01** (ambiguous) partial: The answer correctly states PLS 120's final is TBD and that KAZ 378 does not specify a date, but it incorrectly claims CSCI 408 and PHYS 421 do not mention a final exam, missing that CSCI 408 has a final report/presentation and PHYS 421 has no exam; it also does not flag the ambiguity or ask which course.  
  > The final exam date is currently "TBD" (To Be Determined) for PLS 120 Introduction to Political Theory [S1]. For the other courses: - KAZ 378 (Kazakh Cinema) does not specify a final exam date in the provided context. - CSCI 408 (Senior Project I) does not men
- **u05** (unanswerable) incorrect: The answer asserts that below 50% is an F, but the syllabus does not specify what percentage counts as an F for PLS 120.  
  > In PLS 120, a percentage below 50% counts as an F. The grading scale specifies that a D is from 50-54.99, and anything below that is considered failing [S1].
