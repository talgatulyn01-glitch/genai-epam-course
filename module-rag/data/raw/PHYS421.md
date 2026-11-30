---
doc_id: PHYS421
source_file: PHYS421_parallel_computing_fall2026.pdf
title: PHYS 421 Parallel Computing - Course Specification, Fall 2026
course_code: PHYS 421
course_name: Parallel Computing
school: School of Sciences and Humanities - Physics
term: Fall 2026
language: en
doc_type: course_specification
authority: canonical
last_updated: 2025-03-06
instructors:
- Sergiy Bubin (course leader) <sergiy.bubin@nu.edu.kz>, office 7e.333
- Bekdaulet Shukirgaliyev <bekdaulet.shukirgaliyev@nu.edu.kz>, office 7e.332
tags:
- physics
- elective
- hpc
- openmp
- mpi
- cuda
- opencl
- fall2026
section_meta:
  General course information:
    section_type: course_facts
    tags:
    - credits
    - ects
    - prerequisites
    - course-code
    - elective
  Course description:
    section_type: course_description
  Summative assessment methods:
    section_type: assessment
    tags:
    - term-paper
  Course aims:
    section_type: learning_outcomes
  Course learning outcomes:
    section_type: learning_outcomes
  CLO to PLO mapping:
    section_type: outcome_mapping
    tags:
    - accreditation
    - ansac
  Schedule, location and academic year:
    section_type: schedule
    tags:
    - class-times
    - room
    - recitation
  Course leader and teaching staff:
    section_type: staff_contact
    tags:
    - contact
    - office
  Course outline by week:
    section_type: schedule
    tags:
    - weekly-plan
    - topics
  Learning and teaching methods:
    section_type: teaching_methods
  Summative assessments and weights:
    section_type: assessment
    tags:
    - grading
    - weights
    - quizzes
    - assignments
  Grading scale:
    section_type: assessment
    tags:
    - grading
    - letter-grades
    - nu-grading-policy
  Learning resources and textbooks:
    section_type: readings
    tags:
    - textbooks
    - github
  Course expectations:
    section_type: expectations
    tags:
    - participation
    - email
  Academic integrity statement:
    section_type: integrity_policy
    tags:
    - plagiarism
    - student-code-of-conduct
  Generative AI policy:
    section_type: ai_policy
    tags:
    - ai-policy
    - declaration
    - unrestricted
  E-learning and approval record:
    section_type: admin
---

## General course information

1.   General course information
1.1   School: SSH   1.6   Credits (ECTS): 6
1.2   Course Title: Parallel Computing   1.7   Course Code: PHYS 421
Pre-requisites: PHYS 270 or CSCI151 or CSCI 115   Effective from: 2025
1.3
1.8
1.4   Co-requisites: n/a
Programs (in which the course is offered): BSc in Physics
1.5
☐ Core   ☒ Elective

## Course description

2.   Course description (max.150 words)
This course provides an introduction to parallel programming with an emphasis on applications in
scientific computing. Topics include an overview or relevant aspects of the hardware for parallel
computer systems and parallel programming models (shared memory, distributed memory, and GPU-
based computing), performance considerations, parallel algorithms, scalability, and code
optimization techniques. Practical exercises will involve hands-on experience with using common
libraries and software stacks for parallel computations, such as OpenMP (multithreading), MPI
(message passing), and CUDA/OpenCL (GPU computing) in high-performance computing
environments. The course is suitable for students interested in computational science and data-
intensive research.

## Summative assessment methods

3.   Summative assessment methods (tick if applicable):
3.1   Examination   ☐   3.5 Presentation   ☐
3.2   Term paper   ☒   3.6 Peer-assessment   ☐
3.3   Project   ☐   3.7 Essay   ☐
3.4   Laboratory Practicum   ☐   3.8 Other (specify)   ____________

## Course aims

4.   Course aims

1. Gain an understanding of the fundamental principles of parallel computing and its
importance in solving large-scale scientific and engineering problems.
2. Learn different parallel programming models, including shared memory, distributed
memory, and GPU-based computing.
3. Develop practical skills in writing parallel programs using standard frameworks such as
OpenMP, MPI, and CUDA/OpenCL.
4. Gain an understanding of parallel algorithm design, performance considerations, and
scalability challenges.
5. Learn techniques for analyzing and optimizing parallel code for improved efficiency and
resource utilization.
6. Acquire hands-on experience with high-performance computing environments.
7. Practice writing structured and well-documented parallel code.
1

COURSE SPECIFICATION FORM,
approved by the Academic Council 17.06.2015 (#39)
8. Learn how to verify, interpret, and present research findings.
9. Practice writing technical reports in a scientific format.

## Course learning outcomes

5.   Course learning outcomes (CLOs)
5.1   By the end of the course the student will be able to:
1. Explain fundamental concepts of parallel computing, including parallel architectures,
memory models, and communication mechanisms.
2. Identify suitable parallel programming models (shared memory, distributed memory,
GPU computing) for solving computational problems in scientific applications.
3. Develop and implement parallel programs using OpenMP, MPI, CUDA, and OpenCL
to improve computational efficiency.
4. Analyze the performance of parallel programs, including speedup, efficiency, and
scalability, and apply optimization techniques to enhance performance.
5. Debug and verify parallel code, ensuring correctness, efficiency, and reproducibility
of results.
6. Utilize high-performance computing environments to run and benchmark parallel
applications.
7. Communicate computational results effectively through scientific reports, including
performance analysis and visualization of parallel execution.

2

COURSE SPECIFICATION FORM,
approved by the Academic Council 17.06.2015 (#39)

## CLO to PLO mapping

5.2
CLOs   PLOs
1   2   3   4   5   6
1   X
2   X   X
3   X
4   X   X
5   X   X
6   X   X
7   X

Program Learning Outcomes (ANSAC Student Outcomes):
1. An ability to identify, formulate, and solve broadly defined technical or scientific
problems by applying knowledge of mathematics and fundamental laws of physics to
describe the physical world.
2. An ability to formulate a physical process, procedure or program to meet desired needs.
3. An ability to develop and conduct physical experiments or test hypotheses, analyze and
interpret data and use scientific judgment to draw conclusions.
4. An ability to communicate effectively with a range of audiences.
5. An ability to understand ethical and professional responsibilities and the impact of
physical solutions in global, economic, environmental, and societal contexts.
6. An ability to function effectively on teams that establish goals, plan tasks, meet deadlines,
and analyze risk and uncertainty.

3

COURSE SPECIFICATION FORM,
approved by the Academic Council 17.06.2015 (#39)

by Schools to meet the necessary accreditation requirements.

## Schedule, location and academic year

6. Detailed course information
6.1 Academic Year: 2025   6.3 Schedule (class days, time):
Lectures: TR 9:00AM-10:15AM
Recitations: T 12:00PM-1:15PM
6.2 Semester: Fall   6.4 Location (building, room): 7.507

## Course leader and teaching staff

7.   Course leader and teaching staff
Position   Name   Office   Contact information   Office hours
Course Leader   Sergiy Bubin   7e.333   sergiy.bubin@nu.edu.kz

Course Instructors   Bekdaulet Shukirgaliyev 7e.332   bekdaulet.shukirgaliyev@nu.
edu.kz
Teaching Assistant

## Course outline by week

8.   Course Outline
Week   Session   Topics and Assignments   CLOs
1   2   3 4 5   6   7
1   1   Overview of Parallel Computer Hardware and   X   X   X
Architectures.
2   2   Parallel Programming Models.   X   X   X
3-4   3   Performance considerations, parallel algorithms, and   X   X   X   X
Scalability.
5-6   4   Thread Programming. OpenMP.   X   X   X   X
7-8   5   Message Passing Programming.   X   X   X   X
9-10   6   CUDA programming.   X   X   X   X
11-12   7   OpenCL programming.   X   X   X   X
13-14   8   Using high-performance computing environments.   X   X   X   X   X X   X

## Learning and teaching methods

9.   Learning and Teaching Methods (briefly describe the approaches to teaching and learning to be
employed in the course)
1   Lectures
2   Reading
3   Offline and online discussions
4   Assignment feedback by instructors

4

COURSE SPECIFICATION FORM,
approved by the Academic Council 17.06.2015 (#39)

## Summative assessments and weights

10.   Summative Assessments
#   Week   Activity   Weighting   CLOs
(%)   1   2   3   4 5   6   7
1   Approximately   Term Assignments   70   X   X   X   X X   X   X
every 1-2 weeks
2   Approximately   In-class quizzes   30   X   X   X   X   X   X   X
every 1-2 weeks

## Grading scale

11. Grading
Letter Grade   Percent range   Grade description (where applicable)
A, A-, B+, B, B-, C+, C, C-, D+, D, F   5% step   As per NU grading policy

## Learning resources and textbooks

12. Learning resources (use a full citation and where the texts/materials can be accessed)
E-resources, including, but not limited to:   Github page:
databases, animations, simulations,   https://github.com/NU-PHYS421-2026F
professional blogs, websites, other e-reference
materials (e.g. video, audio, digests)
E-textbooks
Laboratory physical resources
Special software programs
Journals (inc. e-journals)
Text books   Main textbooks of the course:
1. Thomas Rauber and Gudula Rünger, Parallel
Programming for Multicore and Cluster Systems
(3-rd Edition), Springer, 2023
https://doi.org/10.1007/978-3-031-28924-8
2. Peter S. Pacheco and Matthew Malansek, An
Introduction to Parallel Programming (2nd
Edition), Elsevier, 2021
https://doi.org/10.1016/C2015-0-01650-1

## Course expectations

13. Course expectations
Students are expected to participate in every class activity as an integral part of the course, ask
questions, provide feedback, check regularly their NU email and electronic resources course page for
updates and announcements about the course. Safe behavior should be exercised and classroom.

## Academic integrity statement

14. Academic Integrity Statement
You are welcome and encouraged to get assistance in your work from your fellow students, professors
and other sources. However, students are expected to act with integrity and the work you present should
be your own and reflect your own understanding of the subject. Any cases of academic misconduct will
not be tolerated and will be handled in accordance with the procedures defined by the NU Student Code
of Conduct, paragraphs 13-16 (plagiarism and cheating). In particular, using artificial intelligence-based
resources without acknowledgement falls under the category of academic misconduct.

## Generative AI policy

In this course you are welcome to use generative AI tools in a totally unrestricted fashion, for any purpose,
at no penalty. Knowledge and effective use of these tools will be important for your future professional
roles. However, all large language models might produce inaccurate and unreliable output. Therefore, you
will be responsible for any inaccurate, biased, offensive, or otherwise unethical content you submit
5

COURSE SPECIFICATION FORM,
approved by the Academic Council 17.06.2015 (#39)
regardless of whether it originally comes from you or an AI tool. If you use any AI tool, its contribution
must be clearly acknowledged by stating the extent of the AI tool usage and citing the source of the AI
contribution. This must be done by completing a declaration of how AI has been used on the cover page
of the submitted assignment.

## E-learning and approval record

15. E-Learning
N/A
16. Approval and review
Date of Approval:   Minutes #:   Committee: Daniele Malafarina, Dana Alina,
March 6, 2025   Askhat Jumabekov, Ernazar Abdikamalov,
Anton Desyatnikov
Date(s) of Approved Change: Minutes #:   Committee:

6

