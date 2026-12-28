# External baseline reproduction plan

This file distinguishes published methods from ProofLoop's planned adapters. A name in this matrix is not evidence that the original method has been reproduced.

| Baseline | Published task | Required reproduction inputs | Current status |
|---|---|---|---|
| SelfCheckGPT | Black-box hallucination detection from sampled response consistency | Multiple independently sampled answers per prompt; sentence/claim alignment; original scoring procedure | Not integrated |
| FActScore | Atomic factual precision against a knowledge source | Atomic facts, retrieval/knowledge source, support judgments and documented aggregation | Not integrated |
| SAFE | Search-augmented long-form factuality evaluation | Atomic facts, search provider, search-result evidence, SAFE-style iterative query/decision procedure | Not integrated |
| ARES | RAG context relevance, answer faithfulness and answer relevance | Training/validation data for judges, judge models, prediction-powered inference and human labels | Not integrated |
| RAGAS | Reference-free RAG evaluation metrics | Questions, contexts, answers, metric-compatible judge/embedding models and pinned RAGAS version | Not integrated |
| ProofLoop | Adversarial evidence-grounded verification and human-reviewed correction loop | Shared examples, evidence snapshots, human adjudication, correction and retest records | Prototype implemented; benchmark not run |

## Fair comparison rules

1. Use a shared held-out example set and preserve stable example IDs.
2. Provide each method only the inputs it is designed to use. Record extra information available to each method.
3. Do not silently replace a published method with a generic LLM prompt and call it a reproduction.
4. Pin package versions, model IDs, prompts, decoding settings, search snapshots, and configuration.
5. Report method-specific metrics as well as shared claim-verdict metrics. Mark unsupported metrics N/A.
6. Report cost, latency, abstention, coverage, and failure rates. Include setup/training cost for ARES where applicable.
7. Use identical human-adjudicated gold labels and report language-pair sample sizes.
8. Keep the test labels hidden during prompt, threshold and model selection.

## Recommended execution order

- First implement RAGAS and SelfCheckGPT adapters in a pinned environment.
- Implement FActScore-style atomic factual precision with a documented evidence source.
- Implement SAFE only when a stable search provider and snapshot policy are available.
- Treat ARES as a separate training/evaluation workstream; do not claim reproduction without its judge-training and PPI procedure.
- Run ProofLoop on the same records and compare shared metrics.
