# Evaluation summary - `baseline`

- run: `20261216-161433-refactor-check` (started 2026-12-16T16:14:34, 52.0 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code f41101259a8cd176
- judge usage: {'prompt_tokens': 0, 'completion_tokens': 0, 'calls': 0, 'cache_hits': 0}, cost $0.000

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| k=3 | 3 | 0.871 | 0.717 | - |
| k=5 | 5 | 0.881 | 0.756 | - |
| mode=dense | 8 | 0.900 | 0.867 | - |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| k=3 | 3 | 0.422 | 0.933 | 0.806 | 0.721 | 0.800 | 0.950 | 237 | 293 |
| k=5 | 5 | 0.297 | 0.933 | 0.806 | 0.726 | 0.817 | 0.983 | 235 | 261 |
| mode=dense | 8 | 0.223 | 0.933 | 0.817 | 0.735 | 0.867 | 1.000 | 230 | 301 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
