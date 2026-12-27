# Literature review — working outline

**Cutoff:** 27 December 2026  
**Status:** Research map; source-by-source verification and citation capture are still required.

## 1. Indic multilingual and code-mixed NLP

Investigate IndicKLAR, CodeMixBench, COMI-LINGUA, LinCE and GLUECoS for task definitions, language pairs, script/romanization coverage, annotation protocol, licensing and data availability. These resources are not interchangeable: language identification, POS/NER, sentiment, natural language inference and factual verification measure different capabilities.

## 2. Multilingual retrieval

Assess BGE-M3 and multilingual E5 as dense retrieval candidates. Compare against BM25 and hybrid retrieval using MIRACL and Mr. TyDi where task and licence fit. Evaluate query-language/document-language pairs separately; multilingual embedding support does not itself establish reliable Romanized code-mixed retrieval.

## 3. Factuality and claim verification

Review FEVER, HaluEval, TruthfulQA, FActScore and SelfCheckGPT. Distinguish fact verification against evidence from consistency-based hallucination signals, truthfulness-oriented question answering and long-form atomic-fact scoring.

## 4. RAG evaluation

Review RAGAS, ARES, ALCE, RAGTruth and MEMERAG. Record which metrics require reference answers, human labels, an LLM judge or annotated evidence. Avoid presenting framework scores as interchangeable factuality measures.

## 5. Advanced verification

Investigate Chain-of-Verification, uncertainty-guided/adaptive retrieval, multi-stage claim verification, multilingual NLI and evidence aggregation. Verify the December 2026 VICTOR reference supplied in the project brief against a primary publication or official repository before including it as an established method.

## 6. Research gap to test

The proposed contribution is an experimentally evaluated workflow combining language-aware adversarial testing, atomic claim decomposition, independent cross-lingual evidence retrieval, uncertainty-aware verification, human review, correction and independent retesting. Whether this combination improves reliability is an open hypothesis, not a result.

## Source verification checklist

For each paper/dataset/tool, capture the canonical paper, authors, venue/year, official project page, repository, licence, dataset card, task, evaluation metric, limitations and access date. Do not cite secondary summaries when primary sources are available. This working outline intentionally does not invent bibliographic details.
