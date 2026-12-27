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
