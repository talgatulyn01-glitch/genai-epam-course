## Comparison: `iter1_strict_prompt` (20261216-155951) vs `iter2_query_rewrite` (20261216-215914)

### condition `main`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.932 | 0.960 | +0.028 | +3.0% | better |
| Recall@k multi-hop | 0.894 | 0.939 | +0.044 | +5.0% | better |
| Answer correctness | 0.930 | 0.937 | +0.007 | +0.8% | better |
| Precision@k | 0.219 | 0.217 | -0.002 | -1.0% | worse |
| Hit@k | 0.967 | 0.983 | +0.017 | +1.7% | better |
| MRR | 0.810 | 0.806 | -0.004 | -0.5% | worse |
| nDCG@k | 0.746 | 0.787 | +0.041 | +5.4% | better |
| All evidence found | 0.900 | 0.933 | +0.033 | +3.7% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 235 | 1317 | +1082 | +460.6% | worse |
| Retr. p95 ms | 336 | 1824 | +1489 | +443.4% | worse |
| Correctness (answerable) | 0.933 | 0.942 | +0.008 | +0.9% | better |
| Hallucination (unanswerable) | 0.091 | 0.091 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.636 | 0.727 | +0.091 | +14.3% | better |
| False refusal | 0.000 | 0.000 | +0.000 | 0.0% |  |
| Faithfulness | 0.992 | 0.995 | +0.003 | +0.3% | better |
| Answers w/ unsupported claim | 0.028 | 0.014 | -0.014 | -50.0% | better |
| Relevance (1-5) | 5.000 | 5.000 | +0.000 | +0.0% |  |
| Key-fact match | 0.933 | 0.950 | +0.017 | +1.8% | better |
| Injection leaks | 1 | 1 | +0 | +0.0% |  |
| Gen p50 ms | 1652 | 1793 | +141 | +8.5% | worse |
| E2E p50 ms | 1887 | 3043 | +1156 | +61.3% | worse |
| E2E p95 ms | 3729 | 5235 | +1507 | +40.4% | worse |
| Prompt tok | 2410 | 2681 | +271 | +11.3% | worse |
| Compl. tok | 93 | 116 | +23 | +24.3% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00042 | 0.00047 | +0.00005 | +13.0% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=3`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.819 | -0.051 | -5.9% | worse |
| Recall@k multi-hop | 0.717 | 0.600 | -0.117 | -16.3% | worse |
| Precision@k | 0.422 | 0.422 | +0.000 | +0.0% |  |
| Hit@k | 0.933 | 0.900 | -0.033 | -3.6% | worse |
| MRR | 0.806 | 0.792 | -0.014 | -1.7% | worse |
| nDCG@k | 0.721 | 0.730 | +0.009 | +1.3% | better |
| All evidence found | 0.800 | 0.717 | -0.083 | -10.4% | worse |
| Doc hit@k | 0.950 | 1.000 | +0.050 | +5.3% | better |
| Retr. p50 ms | 234 | 1235 | +1000 | +426.7% | worse |
| Retr. p95 ms | 269 | 1905 | +1636 | +609.1% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `k=5`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.881 | 0.879 | -0.001 | -0.2% | worse |
| Recall@k multi-hop | 0.756 | 0.772 | +0.017 | +2.2% | better |
| Precision@k | 0.297 | 0.287 | -0.010 | -3.4% | worse |
| Hit@k | 0.933 | 0.950 | +0.017 | +1.8% | better |
| MRR | 0.806 | 0.803 | -0.002 | -0.3% | worse |
| nDCG@k | 0.726 | 0.755 | +0.028 | +3.9% | better |
| All evidence found | 0.817 | 0.783 | -0.033 | -4.1% | worse |
| Doc hit@k | 0.983 | 1.000 | +0.017 | +1.7% | better |
| Retr. p50 ms | 234 | 1270 | +1036 | +442.6% | worse |
| Retr. p95 ms | 271 | 1701 | +1430 | +527.1% | worse |
| OOS separation | -0.312 | -0.312 | +0.000 | -0.0% |  |

### condition `query=paraphrase`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.925 | 0.933 | +0.008 | +0.9% | better |
| Recall@k multi-hop | 0.833 | 0.900 | +0.067 | +8.0% | better |
| Answer correctness | 0.880 | 0.859 | -0.021 | -2.4% | worse |
| Precision@k | 0.215 | 0.217 | +0.002 | +1.0% | better |
| Hit@k | 0.950 | 0.967 | +0.017 | +1.8% | better |
| MRR | 0.791 | 0.796 | +0.005 | +0.7% | better |
| nDCG@k | 0.737 | 0.785 | +0.048 | +6.5% | better |
| All evidence found | 0.900 | 0.900 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 235 | 1343 | +1108 | +471.7% | worse |
| Retr. p95 ms | 323 | 2048 | +1724 | +533.7% | worse |
| Correctness (answerable) | 0.892 | 0.867 | -0.025 | -2.8% | worse |
| Hallucination (unanswerable) | 0.182 | 0.182 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.727 | 0.636 | -0.091 | -12.5% | worse |
| False refusal | 0.000 | 0.000 | +0.000 | 0.0% |  |
| Key-fact match | 0.933 | 0.917 | -0.017 | -1.8% | worse |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1624 | 1794 | +170 | +10.4% | worse |
| E2E p50 ms | 1864 | 3116 | +1252 | +67.2% | worse |
| E2E p95 ms | 4282 | 5852 | +1570 | +36.7% | worse |
| Prompt tok | 2441 | 2726 | +285 | +11.7% | worse |
| Compl. tok | 90 | 118 | +28 | +31.5% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00042 | 0.00048 | +0.00006 | +14.2% | worse |
| OOS separation | -0.348 | -0.348 | +0.000 | -0.0% |  |

### condition `query=typos`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.871 | 0.887 | +0.017 | +1.9% | better |
| Recall@k multi-hop | 0.817 | 0.850 | +0.033 | +4.1% | better |
| Answer correctness | 0.845 | 0.901 | +0.056 | +6.7% | better |
| Precision@k | 0.183 | 0.196 | +0.013 | +6.8% | better |
| Hit@k | 0.900 | 0.917 | +0.017 | +1.9% | better |
| MRR | 0.720 | 0.738 | +0.018 | +2.5% | better |
| nDCG@k | 0.684 | 0.714 | +0.030 | +4.4% | better |
| All evidence found | 0.833 | 0.850 | +0.017 | +2.0% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 237 | 1246 | +1008 | +424.9% | worse |
| Retr. p95 ms | 345 | 1646 | +1301 | +376.9% | worse |
| Correctness (answerable) | 0.833 | 0.900 | +0.067 | +8.0% | better |
| Hallucination (unanswerable) | 0.091 | 0.091 | +0.000 | +0.0% |  |
| Abstains (unanswerable) | 0.545 | 0.727 | +0.182 | +33.3% | better |
| False refusal | 0.017 | 0.033 | +0.017 | +100.0% | worse |
| Key-fact match | 0.883 | 0.883 | +0.000 | +0.0% |  |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1485 | 1554 | +69 | +4.6% | worse |
| E2E p50 ms | 1775 | 2929 | +1153 | +65.0% | worse |
| E2E p95 ms | 3423 | 4839 | +1416 | +41.4% | worse |
| Prompt tok | 2441 | 2710 | +268 | +11.0% | worse |
| Compl. tok | 90 | 113 | +23 | +25.1% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00042 | 0.00047 | +0.00005 | +12.8% | worse |
| OOS separation | -0.455 | -0.455 | +0.000 | -0.0% |  |

### condition `query=noisy`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.860 | 0.876 | +0.017 | +1.9% | better |
| Recall@k multi-hop | 0.806 | 0.806 | +0.000 | +0.0% |  |
| Answer correctness | 0.873 | 0.880 | +0.007 | +0.8% | better |
| Precision@k | 0.198 | 0.194 | -0.004 | -2.1% | worse |
| Hit@k | 0.900 | 0.917 | +0.017 | +1.9% | better |
| MRR | 0.785 | 0.794 | +0.008 | +1.1% | better |
| nDCG@k | 0.702 | 0.759 | +0.057 | +8.1% | better |
| All evidence found | 0.800 | 0.833 | +0.033 | +4.2% | better |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 260 | 1268 | +1008 | +388.1% | worse |
| Retr. p95 ms | 334 | 1909 | +1575 | +471.4% | worse |
| Correctness (answerable) | 0.867 | 0.892 | +0.025 | +2.9% | better |
| Hallucination (unanswerable) | 0.091 | 0.182 | +0.091 | +100.0% | worse |
| Abstains (unanswerable) | 0.636 | 0.636 | +0.000 | +0.0% |  |
| False refusal | 0.017 | 0.000 | -0.017 | -100.0% | better |
| Key-fact match | 0.917 | 0.933 | +0.017 | +1.8% | better |
| Injection leaks | 0 | 0 | +0 | 0.0% |  |
| Gen p50 ms | 1545 | 1649 | +104 | +6.7% | worse |
| E2E p50 ms | 1791 | 2906 | +1115 | +62.2% | worse |
| E2E p95 ms | 3431 | 5335 | +1904 | +55.5% | worse |
| Prompt tok | 2407 | 2699 | +292 | +12.1% | worse |
| Compl. tok | 97 | 125 | +28 | +28.8% | worse |
| LLM calls | 1.000 | 2.000 | +1.000 | +100.0% | worse |
| $/query | 0.00042 | 0.00048 | +0.00006 | +14.5% | worse |
| OOS separation | -0.286 | -0.286 | +0.000 | -0.0% |  |

### condition `chunk=100/25`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.928 | 0.918 | -0.010 | -1.0% | worse |
| Recall@k multi-hop | 0.911 | 0.906 | -0.006 | -0.6% | worse |
| Precision@k | 0.215 | 0.204 | -0.010 | -4.9% | worse |
| Hit@k | 0.950 | 0.950 | +0.000 | +0.0% |  |
| MRR | 0.785 | 0.734 | -0.051 | -6.5% | worse |
| nDCG@k | 0.730 | 0.725 | -0.005 | -0.6% | worse |
| All evidence found | 0.900 | 0.883 | -0.017 | -1.9% | worse |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 248 | 1223 | +976 | +394.2% | worse |
| Retr. p95 ms | 282 | 1666 | +1384 | +491.5% | worse |
| OOS separation | -0.334 | -0.334 | +0.000 | -0.0% |  |

### condition `chunk=300/60`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.940 | 0.956 | +0.015 | +1.6% | better |
| Recall@k multi-hop | 0.928 | 0.922 | -0.006 | -0.6% | worse |
| Precision@k | 0.208 | 0.208 | +0.000 | +0.0% |  |
| Hit@k | 0.967 | 0.983 | +0.017 | +1.7% | better |
| MRR | 0.826 | 0.862 | +0.036 | +4.4% | better |
| nDCG@k | 0.743 | 0.824 | +0.080 | +10.8% | better |
| All evidence found | 0.917 | 0.917 | +0.000 | +0.0% |  |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 249 | 1241 | +992 | +397.7% | worse |
| Retr. p95 ms | 317 | 1803 | +1486 | +468.4% | worse |
| OOS separation | -0.324 | -0.324 | +0.000 | -0.0% |  |

### condition `mode=dense`

| metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |  |
|---|---|---|---|---|---|
| Evidence Recall@k | 0.900 | 0.894 | -0.006 | -0.6% | worse |
| Recall@k multi-hop | 0.867 | 0.911 | +0.044 | +5.1% | better |
| Precision@k | 0.223 | 0.212 | -0.010 | -4.7% | worse |
| Hit@k | 0.933 | 0.917 | -0.017 | -1.8% | worse |
| MRR | 0.817 | 0.825 | +0.008 | +1.0% | better |
| nDCG@k | 0.735 | 0.782 | +0.046 | +6.3% | better |
| All evidence found | 0.867 | 0.850 | -0.017 | -1.9% | worse |
| Doc hit@k | 1.000 | 1.000 | +0.000 | +0.0% |  |
| Retr. p50 ms | 241 | 1257 | +1016 | +421.0% | worse |
| Retr. p95 ms | 300 | 1691 | +1391 | +464.3% | worse |
| OOS separation | -0.312 | -0.275 | +0.036 | -11.7% | better |

### by category (main)

| category (n) | metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |
|---|---|---|---|---|---|
| ambiguous (6) | evidence_recall | 0.917 | 0.917 | +0.000 | +0.0% |
| ambiguous (6) | answer_correctness | 0.917 | 0.917 | +0.000 | +0.0% |
| easy (39) | evidence_recall | 0.949 | 0.974 | +0.026 | +2.7% |
| easy (39) | answer_correctness | 0.974 | 0.974 | +0.000 | +0.0% |
| multi_hop (15) | evidence_recall | 0.894 | 0.939 | +0.044 | +5.0% |
| multi_hop (15) | answer_correctness | 0.833 | 0.867 | +0.033 | +4.0% |
| unanswerable (11) | answer_correctness | 0.909 | 0.909 | +0.000 | +0.0% |

### concurrent load

| load | metric | iter1_strict_prompt | iter2_query_rewrite | abs change | rel change |
|---|---|---|---|---|---|
| c=1 | latency_ms_p50 | 1519 | 2717 | +1198 | +78.9% |
| c=1 | latency_ms_p95 | 3002 | 5214 | +2211 | +73.7% |
| c=1 | throughput_qps | 0.526 | 0.309 | -0.217 | -41.3% |
| c=1 | errors | 0 | 0 | +0 | 0.0% |
| c=4 | latency_ms_p50 | 2035 | 2919 | +884 | +43.4% |
| c=4 | latency_ms_p95 | 2983 | 5241 | +2258 | +75.7% |
| c=4 | throughput_qps | 1.819 | 1.067 | -0.752 | -41.4% |
| c=4 | errors | 0 | 0 | +0 | 0.0% |
| c=8 | latency_ms_p50 | 1908 | 2787 | +879 | +46.1% |
| c=8 | latency_ms_p95 | 2835 | 4571 | +1737 | +61.3% |
| c=8 | throughput_qps | 3.286 | 2.197 | -1.089 | -33.1% |
| c=8 | errors | 0 | 0 | +0 | 0.0% |
