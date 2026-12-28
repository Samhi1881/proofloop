# Ablation study plan

**Status: NOT RUN.** No ablation results are available.

| ID | Variant | Component removed/changed | Required comparison |
|---|---|---|---|
| A1 | BM25 lexical retrieval | Baseline | Recall@k, MRR, latency |
| A2 | Dense multilingual retrieval | Replace lexical retrieval | Same judged queries/corpus |
| A3 | Hybrid BM25 + dense | Sparse+dense fusion | Same judged queries/corpus |
| A4 | Hybrid + reranker | Add multilingual reranker | Retrieval quality and latency |
| A5 | Fixed top-k | Disable adaptive retrieval | Recall, coverage, cost |
| A6 | Evidence LLM verifier | Remove retrieved evidence | Claim F1 against human labels |
| A7 | Atomic claim verification | Verify response as a whole | Claim-level and response-level agreement |
| A8 | Cross-lingual retrieval | Restrict retrieval to same-language evidence | Per-language retrieval/verification |
| A9 | Human review | Machine verdict only | Precision, disagreement and reviewer workload |

Every comparison must use the same held-out examples, target responses, source corpus and annotation protocol. Report negative findings. Do not infer the contribution of a component from unrelated datasets or different sample sizes.
