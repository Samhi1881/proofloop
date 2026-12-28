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
