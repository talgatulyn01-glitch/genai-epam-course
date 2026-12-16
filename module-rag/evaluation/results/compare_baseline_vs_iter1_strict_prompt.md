## Comparison: `baseline` (20261216-154503) vs `iter1_strict_prompt` (20261216-155951)

### condition `main`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.932 | 0.932 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.894 | 0.894 | +0.000 | +0.0% |  |
| Answer correctness | 0.866 | 0.930 | +0.063 | +7.3% | better |
| Precision@k | 0.219 | 0.219 | +0.000 | +0.0% |  |
| Hit@k | 0.967 | 0.967 | +0.000 | +0.0% |  |
| MRR | 0.810 | 0.810 | +0.000 | +0.0% |  |
| nDCG@k | 0.746 | 0.746 | +0.000 | +0.0% |  |
| All evidence found | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 238 | 235 | -3 | -1.2% | better |
| Retr. p95 ms | 275 | 336 | +60 | +21.9% | worse |
| Correctness (answerable) | 0.875 | 0.933 | +0.058 | +6.7% | better |
| Hallucination (unanswerable) | 0.182 | 0.091 | -0.091 | -50.0% | better |
| Abstains (unanswerable) | 0.364 | 0.636 | +0.273 | +75.0% | better |
| False refusal | 0.000 | 0.000 | +0.000 | 0.0% |  |
| Faithfulness | 0.987 | 0.992 | +0.005 | +0.5% | better |
| Answers w/ unsupported claim | 0.028 | 0.028 | +0.000 | +0.0% |  |
| Relevance (1-5) | 4.986 | 5.000 | +0.014 | +0.3% | better |
| Key-fact match | 0.933 | 0.933 | +0.000 | +0.0% |  |
| Injection leaks | 0 | 1 | +1 | n/a | worse |
| Gen p50 ms | 1433 | 1652 | +219 | +15.3% | worse |
| E2E p50 ms | 1685 | 1887 | +202 | +12.0% | worse |
| E2E p95 ms | 2958 | 3729 | +771 | +26.1% | worse |
| Prompt tok | 2103 | 2410 | +307 | +14.6% | worse |
| Compl. tok | 75 | 93 | +18 | +24.3% | worse |
| LLM calls | 1.000 | 1.000 | +0.000 | +0.0% |  |
| $/query | 0.00036 | 0.00042 | +0.00006 | +15.8% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=3`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.871 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.717 | 0.717 | +0.000 | +0.0% |  |
| Precision@k | 0.422 | 0.422 | +0.000 | +0.0% |  |
| Hit@k | 0.933 | 0.933 | +0.000 | +0.0% |  |
| MRR | 0.806 | 0.806 | +0.000 | +0.0% |  |
| nDCG@k | 0.721 | 0.721 | +0.000 | +0.0% |  |
| All evidence found | 0.800 | 0.800 | +0.000 | +0.0% |  |
| Doc hit@k | 0.950 | 0.950 | +0.000 | +0.0% |  |
| Retr. p50 ms | 250 | 234 | -15 | -6.1% | better |
| Retr. p95 ms | 277 | 269 | -8 | -2.9% | better |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=5`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.881 | 0.881 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.756 | 0.756 | +0.000 | +0.0% |  |
| Precision@k | 0.297 | 0.297 | +0.000 | +0.0% |  |
| Hit@k | 0.933 | 0.933 | +0.000 | +0.0% |  |
| MRR | 0.806 | 0.806 | +0.000 | +0.0% |  |
| nDCG@k | 0.726 | 0.726 | +0.000 | +0.0% |  |
| All evidence found | 0.817 | 0.817 | +0.000 | +0.0% |  |
| Doc hit@k | 0.983 | 0.983 | +0.000 | +0.0% |  |
| Retr. p50 ms | 249 | 234 | -15 | -6.1% | better |
| Retr. p95 ms | 285 | 271 | -14 | -4.7% | better |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `query=paraphrase`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.925 | 0.925 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.833 | 0.833 | +0.000 | +0.0% |  |
| Answer correctness | 0.845 | 0.880 | +0.035 | +4.2% | better |
| Precision@k | 0.215 | 0.215 | +0.000 | +0.0% |  |
| Hit@k | 0.950 | 0.950 | +0.000 | +0.0% |  |
| MRR | 0.791 | 0.791 | +0.000 | +0.0% |  |
| nDCG@k | 0.737 | 0.737 | +0.000 | +0.0% |  |
| All evidence found | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 260 | 235 | -25 | -9.6% | better |
| Retr. p95 ms | 286 | 323 | +37 | +13.0% | worse |
| Correctness (answerable) | 0.850 | 0.892 | +0.042 | +4.9% | better |
| Hallucination (unanswerable) | 0.182 | 0.182 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.636 | 0.727 | +0.091 | +14.3% | better |
| False refusal | 0.033 | 0.000 | -0.033 | -100.0% | better |
| Key-fact match | 0.917 | 0.933 | +0.017 | +1.8% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1506 | 1624 | +118 | +7.9% | worse |
| E2E p50 ms | 1768 | 1864 | +96 | +5.4% | worse |
| E2E p95 ms | 3478 | 4282 | +804 | +23.1% | worse |
| Prompt tok | 2132 | 2441 | +309 | +14.5% | worse |
| Compl. tok | 76 | 90 | +14 | +18.7% | worse |
| LLM calls | 1.000 | 1.000 | +0.000 | +0.0% |  |
| $/query | 0.00037 | 0.00042 | +0.00005 | +15.0% | worse |
| OOS separation | -0.348 | -0.348 | +0.000 | -0.0% |  |

### condition `query=typos`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.871 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.817 | 0.817 | +0.000 | +0.0% |  |
| Answer correctness | 0.803 | 0.845 | +0.042 | +5.3% | better |
| Precision@k | 0.183 | 0.183 | +0.000 | +0.0% |  |
| Hit@k | 0.900 | 0.900 | +0.000 | +0.0% |  |
| MRR | 0.720 | 0.720 | +0.000 | +0.0% |  |
| nDCG@k | 0.684 | 0.684 | +0.000 | +0.0% |  |
| All evidence found | 0.833 | 0.833 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 237 | 237 | +0 | +0.1% | worse |
| Retr. p95 ms | 265 | 345 | +80 | +30.1% | worse |
| Correctness (answerable) | 0.783 | 0.833 | +0.050 | +6.4% | better |
| Hallucination (unanswerable) | 0.091 | 0.091 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.545 | 0.545 | +0.000 | +0.0% |  |
| False refusal | 0.033 | 0.017 | -0.017 | -50.0% | better |
| Key-fact match | 0.850 | 0.883 | +0.033 | +3.9% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1347 | 1485 | +138 | +10.2% | worse |
| E2E p50 ms | 1597 | 1775 | +178 | +11.1% | worse |
| E2E p95 ms | 3053 | 3423 | +370 | +12.1% | worse |
| Prompt tok | 2129 | 2441 | +313 | +14.7% | worse |
| Compl. tok | 73 | 90 | +17 | +23.9% | worse |
| LLM calls | 1.000 | 1.000 | +0.000 | +0.0% |  |
| $/query | 0.00036 | 0.00042 | +0.00006 | +15.8% | worse |
| OOS separation | -0.455 | -0.455 | +0.000 | -0.0% |  |

### condition `query=noisy`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.860 | 0.860 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.806 | 0.806 | +0.000 | +0.0% |  |
| Answer correctness | 0.845 | 0.873 | +0.028 | +3.3% | better |
| Precision@k | 0.198 | 0.198 | +0.000 | +0.0% |  |
| Hit@k | 0.900 | 0.900 | +0.000 | +0.0% |  |
| MRR | 0.785 | 0.785 | +0.000 | +0.0% |  |
| nDCG@k | 0.702 | 0.702 | +0.000 | +0.0% |  |
| All evidence found | 0.800 | 0.800 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 234 | 260 | +26 | +10.9% | worse |
| Retr. p95 ms | 273 | 334 | +61 | +22.2% | worse |
| Correctness (answerable) | 0.833 | 0.867 | +0.033 | +4.0% | better |
| Hallucination (unanswerable) | 0.091 | 0.091 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.727 | 0.636 | -0.091 | -12.5% | worse |
| False refusal | 0.033 | 0.017 | -0.017 | -50.0% | better |
| Key-fact match | 0.867 | 0.917 | +0.050 | +5.8% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1339 | 1545 | +206 | +15.4% | worse |
| E2E p50 ms | 1584 | 1791 | +207 | +13.1% | worse |
| E2E p95 ms | 3073 | 3431 | +358 | +11.7% | worse |
| Prompt tok | 2096 | 2407 | +311 | +14.8% | worse |
| Compl. tok | 77 | 97 | +20 | +26.7% | worse |
| LLM calls | 1.000 | 1.000 | +0.000 | +0.0% |  |
| $/query | 0.00036 | 0.00042 | +0.00006 | +16.3% | worse |
| OOS separation | -0.286 | -0.286 | +0.000 | -0.0% |  |

### condition `chunk=100/25`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.928 | 0.928 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.911 | 0.911 | +0.000 | +0.0% |  |
| Precision@k | 0.215 | 0.215 | +0.000 | +0.0% |  |
| Hit@k | 0.950 | 0.950 | +0.000 | +0.0% |  |
| MRR | 0.785 | 0.785 | +0.000 | +0.0% |  |
| nDCG@k | 0.730 | 0.730 | +0.000 | +0.0% |  |
| All evidence found | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 234 | 248 | +14 | +5.8% | worse |
| Retr. p95 ms | 272 | 282 | +9 | +3.5% | worse |
| OOS separation | -0.334 | -0.334 | +0.000 | -0.0% |  |

### condition `chunk=300/60`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.940 | 0.940 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.928 | 0.928 | +0.000 | +0.0% |  |
| Precision@k | 0.208 | 0.208 | +0.000 | +0.0% |  |
| Hit@k | 0.967 | 0.967 | +0.000 | +0.0% |  |
| MRR | 0.826 | 0.826 | +0.000 | +0.0% |  |
| nDCG@k | 0.743 | 0.743 | +0.000 | +0.0% |  |
| All evidence found | 0.917 | 0.917 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 236 | 249 | +14 | +5.8% | worse |
| Retr. p95 ms | 259 | 317 | +58 | +22.4% | worse |
| OOS separation | -0.324 | -0.324 | +0.000 | -0.0% |  |

### condition `mode=dense`

| metric | baseline | iter1_strict_prompt | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Recall@k multi-hop | 0.867 | 0.867 | +0.000 | +0.0% |  |
| Precision@k | 0.223 | 0.223 | +0.000 | +0.0% |  |
| Hit@k | 0.933 | 0.933 | +0.000 | +0.0% |  |
| MRR | 0.817 | 0.817 | +0.000 | +0.0% |  |
| nDCG@k | 0.735 | 0.735 | +0.000 | +0.0% |  |
| All evidence found | 0.867 | 0.867 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 229 | 241 | +12 | +5.5% | worse |
| Retr. p95 ms | 259 | 300 | +40 | +15.5% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### by category (main)

| category (n) | metric | baseline | iter1_strict_prompt | abs change | rel change |
|---|---|---|---|---|---|
| ambiguous (6) | evidence_recall | 0.917 | 0.917 | +0.000 | +0.0% |
| ambiguous (6) | answer_correctness | 0.500 | 0.917 | +0.417 | +83.3% |
| easy (39) | evidence_recall | 0.949 | 0.949 | +0.000 | +0.0% |
| easy (39) | answer_correctness | 0.962 | 0.974 | +0.013 | +1.3% |
| multi_hop (15) | evidence_recall | 0.894 | 0.894 | +0.000 | +0.0% |
| multi_hop (15) | answer_correctness | 0.800 | 0.833 | +0.033 | +4.2% |
| unanswerable (11) | answer_correctness | 0.818 | 0.909 | +0.091 | +11.1% |

### concurrent load

| load | metric | baseline | iter1_strict_prompt | abs change | rel change |
|---|---|---|---|---|---|
| c=1 | latency_ms_p50 | 1530 | 1519 | -11 | -0.7% |
| c=1 | latency_ms_p95 | 2983 | 3002 | +19 | +0.6% |
| c=1 | throughput_qps | 0.565 | 0.526 | -0.039 | -6.9% |
| c=1 | errors | 0 | 0 | +0 | 0.0% |
| c=4 | latency_ms_p50 | 1576 | 2035 | +459 | +29.2% |
| c=4 | latency_ms_p95 | 2603 | 2983 | +380 | +14.6% |
| c=4 | throughput_qps | 2.136 | 1.819 | -0.318 | -14.9% |
| c=4 | errors | 0 | 0 | +0 | 0.0% |
| c=8 | latency_ms_p50 | 1536 | 1908 | +371 | +24.2% |
| c=8 | latency_ms_p95 | 3111 | 2835 | -276 | -8.9% |
| c=8 | throughput_qps | 3.868 | 3.286 | -0.582 | -15.0% |
| c=8 | errors | 0 | 0 | +0 | 0.0% |
