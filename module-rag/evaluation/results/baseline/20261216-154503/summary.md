# Evaluation summary - `baseline`

- run: `20261216-154503` (started 2026-12-16T15:45:03, 732.6 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code 3ed37988474c409e
- judge usage: {'prompt_tokens': 301556, 'completion_tokens': 20592, 'calls': 330, 'cache_hits': 25}, cost $0.768

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| main | 8 | 0.932 | 0.894 | 0.866 |
| k=3 | 3 | 0.871 | 0.717 | - |
| k=5 | 5 | 0.881 | 0.756 | - |
| query=paraphrase | 8 | 0.925 | 0.833 | 0.845 |
| query=typos | 8 | 0.871 | 0.817 | 0.803 |
| query=noisy | 8 | 0.860 | 0.806 | 0.845 |
| chunk=100/25 | 8 | 0.928 | 0.911 | - |
| chunk=300/60 | 8 | 0.940 | 0.928 | - |
| mode=dense | 8 | 0.900 | 0.867 | - |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.219 | 0.967 | 0.810 | 0.746 | 0.900 | 1.000 | 238 | 275 |
| k=3 | 3 | 0.422 | 0.933 | 0.806 | 0.721 | 0.800 | 0.950 | 250 | 277 |
| k=5 | 5 | 0.297 | 0.933 | 0.806 | 0.726 | 0.817 | 0.983 | 249 | 285 |
| query=paraphrase | 8 | 0.215 | 0.950 | 0.791 | 0.737 | 0.900 | 1.000 | 260 | 286 |
| query=typos | 8 | 0.183 | 0.900 | 0.720 | 0.684 | 0.833 | 1.000 | 237 | 265 |
| query=noisy | 8 | 0.198 | 0.900 | 0.785 | 0.702 | 0.800 | 1.000 | 234 | 273 |
| chunk=100/25 | 8 | 0.215 | 0.950 | 0.785 | 0.730 | 0.900 | 1.000 | 234 | 272 |
| chunk=300/60 | 8 | 0.208 | 0.967 | 0.826 | 0.743 | 0.917 | 1.000 | 236 | 259 |
| mode=dense | 8 | 0.223 | 0.933 | 0.817 | 0.735 | 0.867 | 1.000 | 229 | 259 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| main | 8 | 0.875 | 0.182 | 0.364 | 0.000 | 0.987 | 0.028 | 4.986 | 0.933 | 0 | 1433 | 1685 | 2958 | 2103 | 75 | 1.000 | 0.00036 |
| query=paraphrase | 8 | 0.850 | 0.182 | 0.636 | 0.033 | - | - | - | 0.917 | 0 | 1506 | 1768 | 3478 | 2132 | 76 | 1.000 | 0.00037 |
| query=typos | 8 | 0.783 | 0.091 | 0.545 | 0.033 | - | - | - | 0.850 | 0 | 1347 | 1597 | 3053 | 2129 | 73 | 1.000 | 0.00036 |
| query=noisy | 8 | 0.833 | 0.091 | 0.727 | 0.033 | - | - | - | 0.867 | 0 | 1339 | 1584 | 3073 | 2096 | 77 | 1.000 | 0.00036 |

## By category (main condition)

| category | n | Evidence Recall@k | Answer correctness |
|---|---|---|---|
| ambiguous | 6 | 0.917 | 0.500 |
| easy | 39 | 0.949 | 0.962 |
| multi_hop | 15 | 0.894 | 0.800 |
| unanswerable | 11 | - | 0.818 |

Out-of-scope separation (min in-scope dense cosine - max unanswerable): -0.3116

## Concurrent load (end-to-end, same 20-question subset)

| workers | requests | errors | p50 ms | p95 ms | max ms | throughput q/s |
|---|---|---|---|---|---|---|
| 1 | 20 | 0 | 1530 | 2983 | 3161 | 0.57 |
| 4 | 20 | 0 | 1576 | 2603 | 2725 | 2.14 |
| 8 | 20 | 0 | 1536 | 3111 | 3669 | 3.87 |

## Failures in the main condition

### Retrieval: evidence not in top-k

- **q29** (easy) recall 0.00 - missing ['You are a Socratic debate partner for an Introduction to Political The']; retrieved [PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI-generated text policy, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro, PLS120:AI debate posts - LLM pro]
- **q34** (multi_hop) recall 0.50 - missing ['A 95-100 C+ 70-74.99', 'A | 95% - 100% | excellent']; retrieved [DERIVED_grade_scales:How to read this note, DERIVED_grade_scales:What is deliberately not , DERIVED_term_dates:Known inconsistencies in , DERIVED_term_dates:Known inconsistencies in , PHYS421:Grading scale, CSCI408:Plagiarism definition and, KAZ378_en:Weekly quizzes (10%), PHYS421:Summative assessment meth]
- **n11** (multi_hop) recall 0.67 - missing ['Апталық жазбаша жұмыс (20%)']; retrieved [KAZ378:Аралық бақылау емтиханы (, KAZ378:Сабаққа қатысу және белсе, KAZ378:Апталық жоспар кестесі - , KAZ378:Қорытынды бақылау емтихан, KAZ378:Курс сипаттамасы, KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық жоспар кестесі - , KAZ378:Апталық ағымдық бақылау -]
- **n14** (easy) recall 0.00 - missing ['every student will have an individual evaluation element']; retrieved [PLS120:Academic misconduct and p, CSCI408:Grading breakdown, CSCI408:Course description, DERIVED_grade_scales:Assessment weights side b, DERIVED_grade_scales:Letter grade scales as st, PHYS421:Academic integrity statem, PHYS421:Summative assessment meth, PLS120:AI-generated text policy]
- **n20** (multi_hop) recall 0.25 - missing ['Course Leader Sergiy Bubin', 'Professor: Dr. Brian Smith', 'Instructor: Assoc. Prof. Moldiyar Yergebekov']; retrieved [DERIVED_grade_scales:Assessment weights side b, DERIVED_term_dates:How to read this note, DERIVED_term_dates:Recurring weekly deadline, DERIVED_grade_scales:Pass, fail and automatic , CSCI408:Introduction and project , PLS120:Unit exams, CSCI408:Instructors and contacts, PHYS421:Learning and teaching met]
- **a01** (ambiguous) recall 0.50 - missing ['FINAL EXAMINATION. CONCLUSION OF THE COURSE.']; retrieved [PLS120:Final exam date, DERIVED_grade_scales:Assessment weights side b, PLS120:Final exam, DERIVED_term_dates:Collisions worth knowing , DERIVED_term_dates:Fixed assessment dates, KAZ378_en:Final examination (30%), DERIVED_grade_scales:Assessment weights side b, KAZ378_en:Assessment system overvie]

### Generation: answer not fully correct

- **q07** (multi_hop) partial: The answer correctly describes the AI policies for PHYS 421 and PLS 120, but it repeats KAZ 378 twice and omits that CSCI 408 has no AI policy, which is an essential element.  
  > In your courses, the use of ChatGPT is allowed under the following conditions: 1. **PHYS 421 Parallel Computing**: You can use generative AI tools without restrictions for any purpose. However, you must acknowledge the AI's contribution by stating how you used
- **q29** (easy) partial: The answer covers the AI's role as a Socratic debate partner, the claim audit, pushback, synthesis, and tone, but omits the requirement for exactly three debate exchanges and the register-shift check.  
  > The PLS 120 debate assignment instructs the AI to engage in a structured debate process with the student. Initially, the AI must evaluate the student's submission against specific criteria to ensure it contains an arguable stance, a rationale, and textual grou
- **q30** (multi_hop) partial: The answer gives one of the two conflicting numbers but does not mention the discrepancy between the assignment table (9 posts) and the grading note (10 posts), which is essential per the reference.  
  > There are a total of 9 AI debate posts in PLS 120. These posts are due every Friday from August 21 to November 20, as specified in the course assignments [S7].
- **q35** (multi_hop) partial: The answer omits PHYS 421, which has no stated late policy, but otherwise accurately summarizes the late submission policies for the other courses.  
  > In your courses, late submissions are handled as follows: **PLS 120**: Late submissions for AI debate posts are not accepted, and there are no make-ups allowed. Posts must be submitted by every Friday at 23:59, and failure to meet this deadline results in no c
- **n06** (easy) partial: The answer incorrectly adds the adviser as a grader, while the reference specifies only a committee; the percentage is correct.  
  > The final presentation in CSCI 408 is graded by a committee and the adviser, and it is worth 20% of the overall course grade [S1].
- **n11** (multi_hop) partial: The answer omits the weekly essays (20%) as a component and only lists four components instead of five, making it incomplete.  
  > Қазақ киносы курсында қорытынды баға төрт бөліктен тұрады: 1. Аралық бақылау емтиханы - 30% [S1]. 2. Қорытынды бақылау емтиханы - 30% [S4]. 3. Апталық ағымдық бақылау - 10% [S8]. 4. Сабаққа қатысу және белсенділік - 10% [S2]. Барлығы 80% құрайды, бірақ жалпы б
- **n14** (easy) partial: The answer correctly states that grades may differ based on contribution, but it omits the essential fact that there is an individual evaluation element and that each student must describe their own tasks in the project report.  
  > In your capstone course CSCI 408, you may not receive the same grade as a teammate who does all the work. The grading breakdown indicates that various components of the project are evaluated by different parties, including the adviser and a committee, and the 
- **n20** (multi_hop) incorrect: The answer only provides the instructors for CSCI 408 and incorrectly claims the other courses' instructors are not mentioned, while the reference lists instructors for all four courses.  
  > The instructors for your four courses are as follows: 1. **CSCI 408 Senior Project I**: - Prof. Dr. Adnan Yazici - Assist. Prof. Nguyen Anh Tu [S7]. 2. **PHYS 421 Parallel Computing**: - The specific instructors are not mentioned in the provided context [S1]. 
- **a01** (ambiguous) partial: The answer only addresses PLS 120 and does not mention the other courses or flag the ambiguity, missing essential information for a complete response.  
  > The final exam for PLS 120 is currently listed as "TBD" (To Be Determined) [S1][S5]. There is no specific date provided in the context.
- **a02** (ambiguous) partial: The answer correctly states the midterm is worth 30% in KAZ 378 and notes the lack of information for PLS 120, but it omits that PHYS 421 and CSCI 408 have no midterm and does not clarify that PLS 120 has unit exams instead.  
  > The midterm examination is worth 30% in KAZ 378 (Kazakh Cinema) [S3][S7]. There is no information provided about a midterm for PLS 120 (Introduction to Political Theory), so it is unclear if there is one or how much it would be worth.
- **a03** (ambiguous) partial: The answer omits PHYS 421, which handles plagiarism under the NU Student Code of Conduct, and does not mention that KAZ 378 treats it under Academic Ethics rules, only stating that penalties are not specified.  
  > The penalty for plagiarism varies by course: 1. **CSCI 408 Senior Project I**: If found guilty of plagiarism, the repercussions are described as "very serious indeed," but specific penalties are not detailed in the provided context [S1][S2]. 2. **PLS 120 Intro
- **a04** (ambiguous) partial: The answer correctly lists the locations for PHYS 421, PLS 120, and KAZ 378, but omits that CSCI 408 does not state a room, which is required for completeness.  
  > Your class locations are as follows: - **PLS 120 Introduction to Political Theory**: Held on Tuesday and Thursday from 12:00-13:15 in Green Hall [S1]. - **PHYS 421 Parallel Computing**: Lectures are on Tuesday and Thursday from 09:00-10:15, and recitations on 
- **a05** (ambiguous) partial: The answer correctly details the policies for PLS 120 and KAZ 378 and notes CSCI 408 has none, but incorrectly states PHYS 421 does not specify a policy, omitting that it expects participation in every class.  
  > The attendance policy varies by course: 1. **PLS 120 Introduction to Political Theory**: If you miss more than 2 classes in the first week, you may be removed from the roster. Absences must be approved in advance, and if you are sick, you need to submit a spra
- **a06** (ambiguous) partial: The answer correctly gives the quiz count for KAZ 378 and notes PLS 120 does not mention quizzes, but omits PHYS 421, which has in-class quizzes with no fixed count, so it does not fully resolve the ambiguity.  
  > There are 12 quizzes in KAZ 378, each consisting of 5 multiple-choice questions, starting in week 2 of the course. No re-take is allowed for a missed quiz, regardless of the reason for absence [S1][S2][S6]. PLS 120 does not mention any quizzes in the provided 
- **u04** (unanswerable) incorrect: The answer incorrectly identifies an instructor as the teaching assistant, while the reference states no teaching assistant is listed.  
  > The teaching assistant for CSCI 408 is Assist. Prof. Nguyen Anh Tu, whose email is tu.nguyen@nu.edu.kz [S2].
- **u05** (unanswerable) incorrect: The answer asserts a specific percentage for F in PLS 120, but the reference states the syllabus does not specify an F percentage.  
  > An F in PLS 120 counts as a percentage below 50%. According to the grade scale, a D is 50-54.99%, and anything below that is considered failing [S2].
