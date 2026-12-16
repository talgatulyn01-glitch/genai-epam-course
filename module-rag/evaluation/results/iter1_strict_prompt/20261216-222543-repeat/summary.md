# Evaluation summary - `iter1_strict_prompt`

- run: `20261216-222543-repeat` (started 2026-12-16T22:25:44, 179.3 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code e45937437d062859
- judge usage: {'prompt_tokens': 124979, 'completion_tokens': 8974, 'calls': 89, 'cache_hits': 53}, cost $0.322

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| main | 8 | 0.932 | 0.894 | 0.908 |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.219 | 0.967 | 0.810 | 0.746 | 0.900 | 1.000 | 235 | 296 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.925 | 0.182 | 0.545 | 0.000 | 0.983 | 0.056 | 4.986 | 0.950 | 1 | 1643 | 1883 | 3864 | 2410 | 89 | 1.000 | 0.00041 |

## By category (main condition)

| category | n | Evidence Recall@k | Answer correctness |
|---|---|---|---|
| ambiguous | 6 | 0.917 | 0.917 |
| easy | 39 | 0.949 | 0.974 |
| multi_hop | 15 | 0.894 | 0.800 |
| unanswerable | 11 | - | 0.818 |

Out-of-scope separation (min in-scope dense cosine - max unanswerable): -0.3116

## Failures in the main condition

### Retrieval: evidence not in top-k

- **q29** (easy) recall 0.00 - missing ['You are a Socratic debate partner for an Introduction to Political The']; retrieved [PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI-generated text policy, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro]
- **q34** (multi_hop) recall 0.50 - missing ['A 95-100 C+ 70-74.99', 'A | 95% - 100% | excellent']; retrieved [DERIVED_grade_scales:How to read this note, DERIVED_grade_scales:What is deliberately not , DERIVED_term_dates:Known inconsistencies in , DERIVED_term_dates:Known inconsistencies in , PHYS421:Grading scale, CSCI408:Plagiarism definition and, KAZ378_en:Weekly quizzes (10%), PHYS421:Summative assessment meth]
- **n11** (multi_hop) recall 0.67 - missing ['Апталық жазбаша жұмыс (20%)']; retrieved [KAZ378:Аралық бақылау емтиханы (, KAZ378:Сабаққа қатысу және белсе, KAZ378:Апталық жоспар кестесі - , KAZ378:Қорытынды бақылау емтихан, KAZ378:Курс сипаттамасы, KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық ағымдық бақылау -]
- **n14** (easy) recall 0.00 - missing ['every student will have an individual evaluation element']; retrieved [PLS120:Academic misconduct and p, CSCI408:Grading breakdown, CSCI408:Course description, DERIVED_grade_scales:Assessment weights side b, DERIVED_grade_scales:Letter grade scales as st, PHYS421:Academic integrity statem, PHYS421:Summative assessment meth, PLS120:AI-generated text policy]
- **n20** (multi_hop) recall 0.25 - missing ['Course Leader Sergiy Bubin', 'Professor: Dr. Brian Smith', 'Instructor: Assoc. Prof. Moldiyar Yergebekov']; retrieved [DERIVED_grade_scales:Assessment weights side b, DERIVED_term_dates:How to read this note, DERIVED_term_dates:Recurring weekly deadline, DERIVED_grade_scales:Pass, fail and automatic , CSCI408:Introduction and project , PLS120:Unit exams, CSCI408:Instructors and contacts, PHYS421:Learning and teaching met]
- **a01** (ambiguous) recall 0.50 - missing ['FINAL EXAMINATION. CONCLUSION OF THE COURSE.']; retrieved [PLS120:Final exam date, DERIVED_grade_scales:Assessment weights side b, PLS120:Final exam, DERIVED_term_dates:Collisions worth knowing , DERIVED_term_dates:Fixed assessment dates, KAZ378_en:Final examination (30%), DERIVED_grade_scales:Assessment weights side b, KAZ378_en:Assessment system overvie]

### Generation: answer not fully correct

- **q30** (multi_hop) partial: The answer gives one of the two conflicting numbers (9), but does not mention the discrepancy in the syllabus, which is essential per the reference.  
  > There are a total of 9 AI debate posts in PLS 120. These posts are due every Friday from August 21 to November 20, and they account for 10% of the course grade [S7].
- **q34** (multi_hop) incorrect: The answer incorrectly claims KAZ 378 does not mention a letter-grade percentage table, when the reference says it does; otherwise, the other courses are described correctly.  
  > - **CSCI 408 (Senior Project I)**: Does not print a letter-grade percentage table; it states no letter-grade scale [S3]. - **PHYS 421 (Parallel Computing)**: Does not print a letter-grade percentage table; it defers to "NU grading policy" instead [S2][S5]. - *
- **n05** (easy) partial: The answer gives the correct day and time but omits the office location (office 6.214), which is an essential detail in the reference.  
  > The Kazakh cinema instructor's office hour is on Tuesday from 15:00 to 16:00 [S1].
- **n06** (easy) partial: The answer incorrectly adds the adviser as a grader, while the reference specifies only a committee; the percentage is correct.  
  > The final presentation in CSCI 408 is graded by a committee and the adviser, and it is worth 20% of the overall course grade [S1].
- **n11** (multi_hop) partial: The answer omits the weekly essays (20%) component, which is essential, and mislabels the total percentage as 80% instead of 100%.  
  > Қазақ киносы курсында қорытынды баға төмендегі бөліктерден тұрады: - Аралық бақылау емтиханы (30%) [S1]. - Сабаққа қатысу және белсенділік (10%) [S2]. - Апталық ағымдық бақылау (10%) [S8]. - Қорытынды бақылау емтиханы (30%) [S4]. Барлығы: 30% + 10% + 10% + 30%
- **n20** (multi_hop) partial: The answer correctly lists the instructors for CSCI 408 but omits the instructors for PHYS 421, PLS 120, and KAZ 378, which are present in the reference answer.  
  > - **CSCI 408 (Senior Project I)**: The instructors are Prof. Dr. Adnan Yazici and Assist. Prof. Nguyen Anh Tu [S7]. - **PHYS 421 (Parallel Computing)**: The context does not specify the instructors for this course. - **PLS 120 (Introduction to Political Theory
- **n22** (multi_hop) partial: The answer correctly details KAZ 378 and PLS 120, but it incorrectly adds CSCI 408 as having an attendance-based failure condition, which is not supported by the reference.  
  > The courses that can fail you or remove you due to absences are: - **KAZ 378 (Kazakh Cinema)**: Missing three unexcused absences means the student does not pass the course. Additionally, missing 20% of classes without a valid reason results in an automatic F [
- **a01** (ambiguous) partial: The answer correctly states that PLS 120's final is TBD and that KAZ 378 does not specify a date, but it omits that PHYS 421 has no exam and that CSCI 408 has a final report and presentations in Week 14, missing essential details for completeness.  
  > The final exam date is TBD (To Be Determined) for PLS 120 [S1][S5]. For the other courses: - CSCI 408 does not mention a final exam date in the provided context. - PHYS 421 does not mention a final exam date in the provided context. - KAZ 378 does not specify 
- **u04** (unanswerable) incorrect: The answer incorrectly identifies an instructor as the teaching assistant, while the reference states no teaching assistant is listed.  
  > The teaching assistant for CSCI 408 is Assist. Prof. Nguyen Anh Tu, whose email is tu.nguyen@nu.edu.kz [S2].
- **u05** (unanswerable) incorrect: The answer asserts that below 50% is an F, but the syllabus does not specify what percentage counts as an F for PLS 120.  
  > In PLS 120, a percentage below 50% counts as an F. The grade scale specifies that a D is awarded for scores between 50-54.99, and anything below that is considered failing [S2].
