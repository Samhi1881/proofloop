# Language support registry

ProofLoop treats language support as a set of independently testable capabilities, not a single yes/no label.

## Status tiers

- **Tested and evaluated:** supported by recorded, human-reviewed evaluation examples with reported sample size and metrics.
- **Supported but insufficiently evaluated:** implementation exists, but evidence is too small or incomplete for a performance claim.
- **Experimental or unsupported:** exploratory support or no reliable implementation.

## Capability dimensions

Track language identification, token-level identification, script detection, Romanization handling, code-switch boundary detection, claim extraction, embeddings, retrieval, cross-lingual retrieval, verification and qualified reviewer availability separately.

## Initial registry

| Profile | Current status | What may be claimed |
|---|---|---|
| English | Experimental / implementation pending evaluation | No measured performance yet |
| Indian English–regional-language code-mixing | Experimental architecture target | No specific pair is validated yet |
| Romanized regional-language input | Experimental architecture target | Must not be silently classified as English |
| Mixed native/Roman scripts | Experimental architecture target | Requires script and token-level evaluation |

Language combinations are configurable; do not hard-code a single Indian language. Preserve original user text through every pipeline stage. Optional transliteration or translation may assist retrieval but must remain traceable to the original input.

## Human language-equivalence review

Generated variants are drafts and must not be used as validated language examples until a qualified fluent reviewer evaluates them against the approved source question.

The review endpoint is:

`PATCH /api/v1/experiments/{experiment_id}/matrix/{variant_id}/review`

Required JSON fields:

- `decision`: `APPROVED`, `REJECTED`, `UNCLEAR`, or `WRONG_TRANSLATION`.
- `reviewer_id`: a distinct reviewer label or handle (not a generic placeholder).
- `reviewer_notes`: a rationale of at least 12 non-whitespace characters.
- `corrected_text`: optional, but required and non-blank when the decision is `WRONG_TRANSLATION`.

Reviewers should explicitly inspect preservation of named entities, dates, quantities, negation, uncertainty, presuppositions, and task difficulty. For code-mixed and Romanized text, record whether the intended language mixture and meaning are natural and preserved. A machine-generated variant is never self-approving.

Reviewer labels are self-reported in this research prototype; they are not authenticated identities. This workflow therefore provides traceable review metadata, not proof of reviewer credentials or independence. Production deployments need authenticated reviewer accounts, role controls, and an auditable reviewer qualification process.

A language profile is only considered evaluated when actual human-reviewed examples and a documented evaluation are available. Provider capability, generated variants, and synthetic tests do not establish language accuracy.
