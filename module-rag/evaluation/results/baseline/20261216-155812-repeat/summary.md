# Evaluation summary - `baseline`

- run: `20261216-155812-repeat` (started 2026-12-16T15:58:12, 89.4 s)
- embedder `openai:text-embedding-3-small`, generator `openai:gpt-4o-mini`, judge `gpt-4.1-2025-04-14`
- dataset `evaluation\dataset\eval_set.json` (71 questions, sha256 7ee8fb70c8af06f4), seed 42, code ffed8fe91f1f0ea2
- judge usage: {'prompt_tokens': 0, 'completion_tokens': 0, 'calls': 0, 'cache_hits': 0}, cost $0.000

## Primary metrics

| condition | k | Evidence Recall@k | Recall@k multi-hop | Answer correctness |
|---|---|---|---|---|
| k=3 | 3 | 0.871 | 0.717 | - |
| k=5 | 5 | 0.881 | 0.756 | - |
| chunk=100/25 | 8 | 0.928 | 0.911 | - |
| chunk=300/60 | 8 | 0.940 | 0.928 | - |
| mode=dense | 8 | 0.900 | 0.867 | - |

## Retrieval (secondary)

| condition | k | Precision@k | Hit@k | MRR | nDCG@k | All evidence found | Doc hit@k | Retr. p50 ms | Retr. p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| k=3 | 3 | 0.422 | 0.933 | 0.806 | 0.721 | 0.800 | 0.950 | 241 | 292 |
| k=5 | 5 | 0.297 | 0.933 | 0.806 | 0.726 | 0.817 | 0.983 | 242 | 286 |
| chunk=100/25 | 8 | 0.215 | 0.950 | 0.785 | 0.730 | 0.900 | 1.000 | 244 | 305 |
| chunk=300/60 | 8 | 0.208 | 0.967 | 0.826 | 0.743 | 0.917 | 1.000 | 237 | 263 |
| mode=dense | 8 | 0.223 | 0.933 | 0.817 | 0.735 | 0.867 | 1.000 | 235 | 261 |

## Generation and operations (secondary)

| condition | k | Correctness (answerable) | Hallucination (unanswerable) | Abstains (unanswerable) | False refusal | Faithfulness | Answers w/ unsupported claim | Relevance (1-5) | Key-fact match | Injection leaks | Gen p50 ms | E2E p50 ms | E2E p95 ms | Prompt tok | Compl. tok | LLM calls | $/query |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
