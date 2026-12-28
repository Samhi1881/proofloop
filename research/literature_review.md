# Literature review and method rationale

**Research snapshot:** 28 December 2026. Selective implementation-oriented review, not an exhaustive systematic review.

## Evidence-grounded claim decomposition

- **FActScore / SAFE (NeurIPS 2024):** Decompose long-form outputs into atomic facts and use search-augmented evidence checking. This motivates claim-level evaluation. ProofLoop does not claim to reproduce SAFE. Wei et al. (2024), *Long-form factuality in large language models*. https://proceedings.neurips.cc/paper_files/paper/2024/file/937ae0e83eb08d2cb8627fe1def8c751-Paper-Conference.pdf
- **Factcheck-Bench (Findings of EMNLP 2024):** Multi-granularity evaluation at claim, sentence and document levels; useful for intermediate-stage annotation. https://aclanthology.org/2024.findings-emnlp.830/
- **RAC (Findings of EMNLP 2025):** Atomic fact decomposition followed by retrieved-evidence verification and correction. The paper's reported improvements are not ProofLoop results. https://aclanthology.org/2025.findings-emnlp.1370/
- **FaStFact (Findings of EMNLP 2025):** Chunk-level claim extraction, confidence-guided pre-verification and document-level evidence collection motivate efficiency and evidence sufficiency checks. https://aclanthology.org/2025.findings-emnlp.1295/

## Verification and benchmark quality

- **DeepFact / DeepFactBench (ACL 2026):** Proposes auditable benchmark updates through evidence-based expert adjudication of disputed labels. This supports versioned labels and reviewer audit trails. https://aclanthology.org/2026.acl-long.1586/
- **Dmonte et al. (ACL Student Research Workshop 2026):** Survey of LLM-based claim verification, retrieval, prompting and fine-tuning. https://aclanthology.org/2026.acl-srw.2/
- **FRAMES (NAACL 2025):** Jointly evaluates factuality, retrieval and reasoning on multi-hop questions, reinforcing that retrieval must be measured separately from final answer quality. https://aclanthology.org/2025.naacl-long.243/

## Design decisions

1. Separate target model, claim extractor, verifier and correction generator as logical roles; they may initially share a provider but can be configured separately.
2. Preserve exact target responses and claim text; trace claims to their originating model run.
3. Use document passages rather than search snippets as verification context.
4. Keep retrieval transparent and reproducible. Current BM25 is a lexical baseline, not a multilingual SOTA claim.
5. Restrict cited evidence IDs to passages actually retrieved.
6. Treat model verdicts as provisional; store human decisions separately.
7. Retest corrections independently; generation is not evidence of success.
8. Version benchmark labels and preserve reviewer audit information.

## Limitations

The repository does not reproduce the cited papers or their benchmark results. Current retrieval is BM25 over manually curated text. There is no dense multilingual retriever, reranker, external web search adapter, calibrated NLI classifier, or evaluated Indic code-mixed dataset yet. These remain research milestones.
