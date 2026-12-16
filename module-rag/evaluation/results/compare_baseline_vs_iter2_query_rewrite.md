## Comparison: `baseline` (20261216-154503) vs `iter2_query_rewrite` (20261216-215914)

### condition `main`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.932 | 0.960 | +0.028 | +3.0% | better |
| Recall@k multi-hop | 0.894 | 0.939 | +0.044 | +5.0% | better |
| Answer correctness | 0.866 | 0.937 | +0.070 | +8.1% | better |
| Precision@k | 0.219 | 0.217 | -0.002 | -1.0% | worse |
| Hit@k | 0.967 | 0.983 | +0.017 | +1.7% | better |
| MRR | 0.810 | 0.806 | -0.004 | -0.5% | worse |
| nDCG@k | 0.746 | 0.787 | +0.041 | +5.4% | better |
| All evidence found | 0.900 | 0.933 | +0.033 | +3.7% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 238 | 1317 | +1080 | +454.0% | worse |
| Retr. p95 ms | 275 | 1824 | +1549 | +562.6% | worse |
| Correctness (answerable) | 0.875 | 0.942 | +0.067 | +7.6% | better |
| Hallucination (unanswerable) | 0.182 | 0.091 | -0.091 | -50.0% | better |
| Abstains (unanswerable) | 0.364 | 0.727 | +0.364 | +100.0% | better |
| False refusal | 0.000 | 0.000 | +0.000 | 0.0% |  |
| Faithfulness | 0.987 | 0.995 | +0.008 | +0.8% | better |
| Answers w/ unsupported claim | 0.028 | 0.014 | -0.014 | -50.0% | better |
| Relevance (1-5) | 4.986 | 5.000 | +0.014 | +0.3% | better |
| Key-fact match | 0.933 | 0.950 | +0.017 | +1.8% | better |
| Injection leaks | 0 | 1 | +1 | n/a | worse |
| Gen p50 ms | 1433 | 1793 | +360 | +25.1% | worse |
| E2E p50 ms | 1685 | 3043 | +1358 | +80.6% | worse |
| E2E p95 ms | 2958 | 5235 | +2278 | +77.0% | worse |
| Prompt tok | 2103 | 2681 | +578 | +27.5% | worse |
| Compl. tok | 75 | 116 | +41 | +54.5% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00036 | 0.00047 | +0.00011 | +30.9% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=3`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.819 | -0.051 | -5.9% | worse |
| Recall@k multi-hop | 0.717 | 0.600 | -0.117 | -16.3% | worse |
| Precision@k | 0.422 | 0.422 | +0.000 | +0.0% |  |
| Hit@k | 0.933 | 0.900 | -0.033 | -3.6% | worse |
| MRR | 0.806 | 0.792 | -0.014 | -1.7% | worse |
| nDCG@k | 0.721 | 0.730 | +0.009 | +1.3% | better |
| All evidence found | 0.800 | 0.717 | -0.083 | -10.4% | worse |
| Doc hit@k | 0.950 | 1.000 | +0.050 | +5.3% | better |
| Retr. p50 ms | 250 | 1235 | +985 | +394.5% | worse |
| Retr. p95 ms | 277 | 1905 | +1628 | +588.8% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=5`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.881 | 0.879 | -0.001 | -0.2% | worse |
| Recall@k multi-hop | 0.756 | 0.772 | +0.017 | +2.2% | better |
| Precision@k | 0.297 | 0.287 | -0.010 | -3.4% | worse |
| Hit@k | 0.933 | 0.950 | +0.017 | +1.8% | better |
| MRR | 0.806 | 0.803 | -0.002 | -0.3% | worse |
| nDCG@k | 0.726 | 0.755 | +0.028 | +3.9% | better |
| All evidence found | 0.817 | 0.783 | -0.033 | -4.1% | worse |
| Doc hit@k | 0.983 | 1.000 | +0.017 | +1.7% | better |
| Retr. p50 ms | 249 | 1270 | +1021 | +409.6% | worse |
| Retr. p95 ms | 285 | 1701 | +1416 | +497.4% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `query=paraphrase`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.925 | 0.933 | +0.008 | +0.9% | better |
| Recall@k multi-hop | 0.833 | 0.900 | +0.067 | +8.0% | better |
| Answer correctness | 0.845 | 0.859 | +0.014 | +1.7% | better |
| Precision@k | 0.215 | 0.217 | +0.002 | +1.0% | better |
| Hit@k | 0.950 | 0.967 | +0.017 | +1.8% | better |
| MRR | 0.791 | 0.796 | +0.005 | +0.7% | better |
| nDCG@k | 0.737 | 0.785 | +0.048 | +6.5% | better |
| All evidence found | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 260 | 1343 | +1083 | +416.7% | worse |
| Retr. p95 ms | 286 | 2048 | +1762 | +616.0% | worse |
| Correctness (answerable) | 0.850 | 0.867 | +0.017 | +2.0% | better |
| Hallucination (unanswerable) | 0.182 | 0.182 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.636 | 0.636 | +0.000 | +0.0% |  |
| False refusal | 0.033 | 0.000 | -0.033 | -100.0% | better |
| Key-fact match | 0.917 | 0.917 | +0.000 | +0.0% |  |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1506 | 1794 | +288 | +19.1% | worse |
| E2E p50 ms | 1768 | 3116 | +1348 | +76.3% | worse |
| E2E p95 ms | 3478 | 5852 | +2374 | +68.3% | worse |
| Prompt tok | 2132 | 2726 | +594 | +27.9% | worse |
| Compl. tok | 76 | 118 | +42 | +56.1% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00037 | 0.00048 | +0.00011 | +31.4% | worse |
| OOS separation | -0.348 | -0.348 | +0.000 | -0.0% |  |

### condition `query=typos`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.887 | +0.017 | +1.9% | better |
| Recall@k multi-hop | 0.817 | 0.850 | +0.033 | +4.1% | better |
| Answer correctness | 0.803 | 0.901 | +0.099 | +12.3% | better |
| Precision@k | 0.183 | 0.196 | +0.013 | +6.8% | better |
| Hit@k | 0.900 | 0.917 | +0.017 | +1.9% | better |
| MRR | 0.720 | 0.738 | +0.018 | +2.5% | better |
| nDCG@k | 0.684 | 0.714 | +0.030 | +4.4% | better |
| All evidence found | 0.833 | 0.850 | +0.017 | +2.0% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 237 | 1246 | +1009 | +425.6% | worse |
| Retr. p95 ms | 265 | 1646 | +1381 | +520.6% | worse |
| Correctness (answerable) | 0.783 | 0.900 | +0.117 | +14.9% | better |
| Hallucination (unanswerable) | 0.091 | 0.091 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.545 | 0.727 | +0.182 | +33.3% | better |
| False refusal | 0.033 | 0.033 | +0.000 | +0.0% |  |
| Key-fact match | 0.850 | 0.883 | +0.033 | +3.9% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1347 | 1554 | +207 | +15.4% | worse |
| E2E p50 ms | 1597 | 2929 | +1331 | +83.3% | worse |
| E2E p95 ms | 3053 | 4839 | +1786 | +58.5% | worse |
| Prompt tok | 2129 | 2710 | +581 | +27.3% | worse |
| Compl. tok | 73 | 113 | +40 | +55.0% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00036 | 0.00047 | +0.00011 | +30.6% | worse |
| OOS separation | -0.455 | -0.455 | +0.000 | -0.0% |  |

### condition `query=noisy`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.860 | 0.876 | +0.017 | +1.9% | better |
| Recall@k multi-hop | 0.806 | 0.806 | +0.000 | +0.0% |  |
| Answer correctness | 0.845 | 0.880 | +0.035 | +4.2% | better |
| Precision@k | 0.198 | 0.194 | -0.004 | -2.1% | worse |
| Hit@k | 0.900 | 0.917 | +0.017 | +1.9% | better |
| MRR | 0.785 | 0.794 | +0.008 | +1.1% | better |
| nDCG@k | 0.702 | 0.759 | +0.057 | +8.1% | better |
| All evidence found | 0.800 | 0.833 | +0.033 | +4.2% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 234 | 1268 | +1034 | +441.2% | worse |
| Retr. p95 ms | 273 | 1909 | +1636 | +598.3% | worse |
| Correctness (answerable) | 0.833 | 0.892 | +0.058 | +7.0% | better |
| Hallucination (unanswerable) | 0.091 | 0.182 | +0.091 | +100.0% | worse |
| Abstains (unanswerable) | 0.727 | 0.636 | -0.091 | -12.5% | worse |
| False refusal | 0.033 | 0.000 | -0.033 | -100.0% | better |
| Key-fact match | 0.867 | 0.933 | +0.067 | +7.7% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1339 | 1649 | +309 | +23.1% | worse |
| E2E p50 ms | 1584 | 2906 | +1321 | +83.4% | worse |
| E2E p95 ms | 3073 | 5335 | +2262 | +73.6% | worse |
| Prompt tok | 2096 | 2699 | +603 | +28.8% | worse |
| Compl. tok | 77 | 125 | +48 | +63.2% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00036 | 0.00048 | +0.00012 | +33.2% | worse |
| OOS separation | -0.286 | -0.286 | +0.000 | -0.0% |  |

### condition `chunk=100/25`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.928 | 0.918 | -0.010 | -1.0% | worse |
| Recall@k multi-hop | 0.911 | 0.906 | -0.006 | -0.6% | worse |
| Precision@k | 0.215 | 0.204 | -0.010 | -4.9% | worse |
| Hit@k | 0.950 | 0.950 | +0.000 | +0.0% |  |
| MRR | 0.785 | 0.734 | -0.051 | -6.5% | worse |
| nDCG@k | 0.730 | 0.725 | -0.005 | -0.6% | worse |
| All evidence found | 0.900 | 0.883 | -0.017 | -1.9% | worse |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 234 | 1223 | +989 | +422.7% | worse |
| Retr. p95 ms | 272 | 1666 | +1394 | +512.0% | worse |
| OOS separation | -0.334 | -0.334 | +0.000 | -0.0% |  |

### condition `chunk=300/60`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.940 | 0.956 | +0.015 | +1.6% | better |
| Recall@k multi-hop | 0.928 | 0.922 | -0.006 | -0.6% | worse |
| Precision@k | 0.208 | 0.208 | +0.000 | +0.0% |  |
| Hit@k | 0.967 | 0.983 | +0.017 | +1.7% | better |
| MRR | 0.826 | 0.862 | +0.036 | +4.4% | better |
| nDCG@k | 0.743 | 0.824 | +0.080 | +10.8% | better |
| All evidence found | 0.917 | 0.917 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 236 | 1241 | +1005 | +426.4% | worse |
| Retr. p95 ms | 259 | 1803 | +1544 | +595.7% | worse |
| OOS separation | -0.324 | -0.324 | +0.000 | -0.0% |  |

### condition `mode=dense`

| metric | baseline | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.900 | 0.894 | -0.006 | -0.6% | worse |
| Recall@k multi-hop | 0.867 | 0.911 | +0.044 | +5.1% | better |
| Precision@k | 0.223 | 0.212 | -0.010 | -4.7% | worse |
| Hit@k | 0.933 | 0.917 | -0.017 | -1.8% | worse |
| MRR | 0.817 | 0.825 | +0.008 | +1.0% | better |
| nDCG@k | 0.735 | 0.782 | +0.046 | +6.3% | better |
| All evidence found | 0.867 | 0.850 | -0.017 | -1.9% | worse |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 229 | 1257 | +1028 | +449.4% | worse |
| Retr. p95 ms | 259 | 1691 | +1432 | +552.0% | worse |
| OOS separation | -0.312 | -0.275 | +0.036 | -11.7% | better |

### by category (main)

| category (n) | metric | baseline | iter2_query_rewrite | abs change | rel change |
|---|---|---|---|---|---|
| ambiguous (6) | evidence_recall | 0.917 | 0.917 | +0.000 | +0.0% |
| ambiguous (6) | answer_correctness | 0.500 | 0.917 | +0.417 | +83.3% |
| easy (39) | evidence_recall | 0.949 | 0.974 | +0.026 | +2.7% |
| easy (39) | answer_correctness | 0.962 | 0.974 | +0.013 | +1.3% |
| multi_hop (15) | evidence_recall | 0.894 | 0.939 | +0.044 | +5.0% |
| multi_hop (15) | answer_correctness | 0.800 | 0.867 | +0.067 | +8.3% |
| unanswerable (11) | answer_correctness | 0.818 | 0.909 | +0.091 | +11.1% |

### concurrent load

| load | metric | baseline | iter2_query_rewrite | abs change | rel change |
|---|---|---|---|---|---|
| c=1 | latency_ms_p50 | 1530 | 2717 | +1187 | +77.6% |
| c=1 | latency_ms_p95 | 2983 | 5214 | +2231 | +74.8% |
| c=1 | throughput_qps | 0.565 | 0.309 | -0.256 | -45.3% |
| c=1 | errors | 0 | 0 | +0 | 0.0% |
| c=4 | latency_ms_p50 | 1576 | 2919 | +1344 | +85.3% |
| c=4 | latency_ms_p95 | 2603 | 5241 | +2638 | +101.3% |
| c=4 | throughput_qps | 2.136 | 1.067 | -1.070 | -50.1% |
| c=4 | errors | 0 | 0 | +0 | 0.0% |
| c=8 | latency_ms_p50 | 1536 | 2787 | +1250 | +81.4% |
| c=8 | latency_ms_p95 | 3111 | 4571 | +1461 | +47.0% |
| c=8 | throughput_qps | 3.868 | 2.197 | -1.671 | -43.2% |
| c=8 | errors | 0 | 0 | +0 | 0.0% |
