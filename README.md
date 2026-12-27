# ProofLoop

**Catch. Verify. Correct.**

ProofLoop is an open-source platform for stress-testing generative AI systems, verifying factual claims against independent evidence, recording human-reviewed failures, and measuring evidence-grounded corrections across multilingual and code-mixed inputs.

> Research honesty is a product feature. A metric is displayed only when it comes from a recorded run with a known sample size. Synthetic fixtures are labelled and never presented as live model results.

## Project status

This repository is being bootstrapped. The first milestone is a small, end-to-end foundation: experiment configuration, adversarial question review, provider-backed model runs, claim/evidence verification, human review, and persistent Failure Cards. Advanced multilingual benchmarks and SOTA comparisons are staged behind explicit research and evaluation work.

## Core loop

**BREAK → VERIFY → CONFIRM → FIX → RE-MEASURE**

## Planned architecture

- `frontend/` — Next.js, React, TypeScript and Tailwind user interface.
- `backend/` — FastAPI service, experiment orchestration and persistence.
- `research/` — literature review, baseline registry, model selection and protocols.
- `docs/` — architecture, setup, API and language-support documentation.

The exact language scope is configurable. ProofLoop does not assume that Romanized Indian-language text is English, and it does not claim equal validation across all language combinations.

## Quick start

Setup instructions will be expanded as the first runnable milestone is committed. See [docs/setup.md](docs/setup.md).

## Scientific integrity

- No fabricated model responses, citations, benchmark scores or human labels.
- No language is labelled evaluated without recorded evaluation data.
- Machine-generated judgements are kept separate from human review.
- Baselines are described as reproductions only when the published method is faithfully implemented; otherwise they are labelled adaptations.

## License

Apache-2.0. See [LICENSE](LICENSE).