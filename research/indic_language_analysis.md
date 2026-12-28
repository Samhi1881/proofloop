# Indic and code-mixed language evaluation

**Status: NOT EVALUATED.** The current system stores a user-selected language profile and preserves original prompt/response text. This is not language identification, token-level code-switch detection or validated multilingual support.

## Scope
The intended scope is Indian English–regional-language code-mixing broadly. Do not hard-code one language pair. Profiles may represent any combination, native script, Romanized text and mixed scripts, but each capability must be evaluated separately.

## Capability registry
| Capability | Current implementation | Evaluation status |
|---|---|---|
| Preserve original text | Stored verbatim in question/run records | Software-level only |
| User-selected language profile | Configurable experiment field | Not linguistically validated |
| Automatic language identification | Not implemented | NOT RUN |
| Token-level code-switch detection | Not implemented | NOT RUN |
| Script identification | Not implemented | NOT RUN |
| Transliteration normalisation | Not implemented | NOT RUN |
| Multilingual embeddings | Not implemented | NOT RUN |
| Cross-lingual retrieval | Not implemented | NOT RUN |
| Language-specific claim extraction | LLM prompt requests original-language preservation | NOT EVALUATED |
| Human reviewer language qualification | Reviewer label field only | Not implemented |

## Dataset candidates to assess
IndicKLAR, CodeMixBench, COMI-LINGUA, LinCE and GLUECoS. Verify task compatibility, licensing, access, language/script coverage and annotation quality before use. Do not combine language identification or POS datasets with factuality benchmarks as if they measured the same task.

## Reporting
For every language/script profile, report sample size, source and dataset version, reviewer language competence, code-switch pattern, script, retrieval-language pairing, claim extraction quality, retrieval recall and claim verification metrics. Mark profiles with inadequate samples as experimental or insufficiently evaluated.
