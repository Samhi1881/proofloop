# Language registry and evaluation policy

ProofLoop accepts questions across English and the 22 scheduled Indian languages. The language registry is exposed at `GET /api/v1/languages` and is used by the frontend experiment selector.

## Writing formats

Each language can be recorded under three input tracks:

- `native`: the language's native script.
- `romanized`: the language represented in Latin script.
- `code_mixed`: a natural mixture of English and another language.

These are experiment labels, not a claim that every language/model combination has equal quality.

## Provider coverage versus measured reliability

The registry keeps provider capabilities separate:

- Sarvam Translate: documented for 22 Indian languages plus English.
- Sarvam-105B: documented for 10 Indian languages plus English; accepts native-script, Romanized and code-mixed input.
- ProofLoop evaluation status: initially `NOT_TESTED` for every language.

The Sarvam-105B model accepts text prompts without a language-code parameter. Do not infer its support or accuracy for a language solely because Sarvam Translate supports that language.

## Current language inventory

| Language | BCP-47 code | Sarvam Translate | Sarvam-105B documented |
|---|---|---:|---:|
| English | en-IN | Yes | Yes |
| Assamese | as-IN | Yes | Not listed |
| Bengali | bn-IN | Yes | Yes |
| Bodo | brx-IN | Yes | Not listed |
| Dogri | doi-IN | Yes | Not listed |
| Gujarati | gu-IN | Yes | Yes |
| Hindi | hi-IN | Yes | Yes |
| Kannada | kn-IN | Yes | Yes |
| Kashmiri | ks-IN | Yes | Not listed |
| Konkani | kok-IN | Yes | Not listed |
| Maithili | mai-IN | Yes | Not listed |
| Malayalam | ml-IN | Yes | Yes |
| Manipuri (Meitei) | mni-IN | Yes | Not listed |
| Marathi | mr-IN | Yes | Yes |
| Nepali | ne-IN | Yes | Not listed |
| Odia | od-IN | Yes | Yes |
| Punjabi | pa-IN | Yes | Yes |
| Sanskrit | sa-IN | Yes | Not listed |
| Santali | sat-IN | Yes | Not listed |
| Sindhi | sd-IN | Yes | Not listed |
| Tamil | ta-IN | Yes | Yes |
| Telugu | te-IN | Yes | Yes |
| Urdu | ur-IN | Yes | Not listed |

"Not listed" means the current Sarvam-105B model page does not document that language among its 10 Indian languages. It does not mean ProofLoop blocks user input or that no other model may support it.

## Verification status policy

- `NOT_TESTED`: no ProofLoop evaluation exists.
- `TESTED_UNREVIEWED`: model output exists, but a fluent reviewer has not checked it.
- `HUMAN_REVIEWED`: a reviewer assessed the output; this alone does not imply the answer is correct.
- `VERIFIED`: the relevant claim has evidence and a documented human decision.

The current API returns `NOT_TESTED` for all 23 entries. Later work should derive status and counts from persisted evaluation records rather than editing static labels.

## Sources

- Sarvam supported-language matrix: https://docs.sarvam.ai/api/getting-started/supported-languages
- Sarvam-105B model page: https://docs.sarvam.ai/api/token-factory/models/sarvam-105b


## Semantic-equivalence matrix workflow

After an adversarial source question is approved, the experiment API can generate a bounded set of language variants:

- `POST /api/v1/experiments/{experiment_id}/matrix`
- Request body: `question_id`, `language_codes` and `formats`.
- A request may create up to 30 variants.
- Each generated variant is stored as `PENDING_HUMAN_REVIEW`.
- `GET /api/v1/experiments/{experiment_id}/matrix` retrieves the saved variants.
- `PATCH /api/v1/experiments/{experiment_id}/matrix/{variant_id}/review` records a fluent review decision: `APPROVED`, `REJECTED`, `UNCLEAR` or `WRONG_TRANSLATION`.

For `WRONG_TRANSLATION`, the reviewer must provide `corrected_text`. The API records reviewer identity, notes and review timestamp. The frontend currently exposes matrix generation and displays draft variants; reviewer decision controls are available through the API and will be added to the workspace in the next UI pass.

A generated translation is never treated as proof of semantic equivalence. Comparative model evaluation must use only variants that have been explicitly approved by a fluent reviewer. Keep the original question unchanged and preserve the generated text, corrected text and reviewer decision for auditability.
