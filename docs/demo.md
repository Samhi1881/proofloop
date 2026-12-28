# ProofLoop live demo walkthrough

This walkthrough exercises the implemented workflow. A live factual failure is not guaranteed: if the target model answers correctly, show the correct result. Never stage a fake failure as if it were a live model output.

## Before the demo

1. Configure `OPENAI_API_KEY`, `OPENAI_MODEL`, and `OPENAI_API_MODE` in `backend/.env`.
2. Configure `PROOFLOOP_VERIFIER_MODEL` to a model identifier different from the target model if demonstrating independent retesting.
3. Add an authorised, reliable source text in the Evidence Library before running the experiment.
4. Ensure the source covers the topic of the questions being generated.

## Live workflow

1. Open the dashboard at http://localhost:3000.
2. Create an experiment and select the input language profile. Explain that the profile is metadata; the current build does not automatically detect or validate language.
3. Generate the five adversarial questions and review/edit/approve them.
4. Run the approved questions. Explain that the app stores exact prompts, responses, model, timestamps, latency and token usage.
5. Show atomic claims extracted from the real model response.
6. Inspect BM25-retrieved evidence passages and source metadata. Explain that retrieval is lexical over the curated evidence library, not a web crawler or multilingual semantic retriever.
7. Show the machine verdict and confidence. Explain that it is provisional, evidence-conditioned and not a human label.
8. Confirm, overturn or mark unclear as a human reviewer. Only a human-confirmed CONTRADICTED claim creates a Failure Card.
9. Open the Failure Card and draft an evidence-grounded correction. Inspect the correction before proceeding.
10. Retest using a distinct verifier model. Show the persisted verdict and explain that SUPPORTED is evidence from the configured evaluator, not a formal guarantee.
11. Export experiment JSON or use `python -m app.replay FC-...` to inspect stored records without rerunning a model.

## What to say about evaluation

- Software tests are not benchmark results.
- No public held-out benchmark, human-annotated language dataset, baseline comparison or ablation is claimed as completed until the repository contains those experiment artifacts.
- If no factual failure appears in the live run, use only a clearly labelled recorded experiment if one exists. Do not alter the live result or invent evidence.
