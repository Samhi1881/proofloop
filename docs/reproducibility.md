# Reproducible experiment records

**Status:** protocol and local manifest generator are available. Existing live pipeline runs are not automatically guaranteed to populate every field below; do not describe a run as fully reproducible until its artifacts and metadata have been saved.

## Minimum record

Every benchmark or ablation run should have a unique run ID and record:

- dataset name, release/version, official split, sample IDs and SHA-256 of the exact local input;
- prediction artifact path and SHA-256;
- target provider/model and independent verifier provider/model (when used);
- prompt/template version or prompt-file SHA-256;
- retrieval method, corpus version/hash, top-k, reranker and threshold settings;
- decoding parameters, random seed where supported, software commit SHA;
- start/end timestamps, per-example and aggregate latency, token counts and cost where available;
- metric definitions, scored N, missing IDs, exclusions and output artifact path.

Never include API keys, authorization headers, cookies, personal data or raw secrets in a manifest. Use pseudonymous annotator IDs in shared artifacts.

## Create a manifest

From the repository root:

```powershell
python backend/scripts/create_experiment_manifest.py `
  --dataset backend/data/public_benchmarks/fever/shared_task_dev.jsonl `
  --predictions backend/data/public_benchmarks/predictions/fever-proofloop.jsonl `
  --dataset-name FEVER --dataset-version shared_task_dev `
  --split shared_task_dev --provider sarvam --model sarvam-105b `
  --verifier-provider openrouter --verifier-model nvidia/nemotron-3.5-super-vl:free `
  --prompt-version proofloop-verification-v1 `
  --retrieval-method bm25 --top-k 5 `
  --output backend/data/public_benchmarks/manifests/fever-proofloop.json
```

The generator hashes the exact dataset and prediction files and records the supplied non-secret run configuration. It does not run inference, verify provider claims, calculate benchmark scores, or prove that metadata is truthful. Supply only values that match the actual run.


## Automatic application provenance

New experiments created through the standard experiment API and the quick-check pipeline now persist a provenance snapshot in SQLite:

- `experiment_provenance`: selected provider/model, API mode, endpoint hostname (never the full URL or credentials), verifier provider/model/configured flag, retrieval-method setting, prompt-version setting, optional software commit and creation timestamp.
- `run_provenance`: SHA-256 of the exact user prompt, temperature, provider/model, API mode, endpoint hostname, verifier configuration, retrieval-method setting, optional software commit and record timestamp.

The experiment JSON export includes these records. Older runs created before this schema was introduced may have no provenance row; the export preserves that absence rather than fabricating metadata.

Verification attempts are tracked separately from target-model runs in `verification_attempts`. Each attempt records its run ID, outcome status (`RUNNING`, `PENDING_HUMAN_REVIEW`, `NO_CLAIMS`, `NO_EVIDENCE`, or `FAILED`), configured verifier provider/model, whether the verifier configuration is marked independent, safe error code/message when a call fails, claim count, and start/finish timestamps. `PENDING_HUMAN_REVIEW` means at least one evidence-backed claim was sent to the verifier; `NO_CLAIMS` means extraction produced no usable claims; `NO_EVIDENCE` means claims were extracted but none had matching curated evidence, so the independent verifier was not called. The API response also exposes `verifier_invoked`, `verifier_call_count`, and `evidence_backed_claim_count`. A completed extraction/retrieval pass is not itself proof that a verifier evaluated a claim. Experiment exports include the attempt history. A failed verifier attempt does not change a successful target-model run into a failed generation run. The independence flag reflects the configured separate verifier credentials/base URL/model; it is configuration metadata, not cryptographic proof of organizational or infrastructure independence.

Optional environment variables:
- `PROOFLOOP_PROMPT_VERSION`: label for the active prompt/template version (default: `unspecified`).
- `PROOFLOOP_RETRIEVAL_METHOD`: label for the configured retrieval method (default: `bm25`).
- `PROOFLOOP_GIT_COMMIT`: source commit SHA supplied by the deployment/build process (otherwise null).

**Scope limitation:** these values record the application configuration supplied at runtime. They do not hash every system prompt, verifier prompt, evidence corpus or model-provider response, and they do not independently attest that a provider/model label is truthful. The stored prompt hash covers the user prompt text, not hidden system instructions. Do not claim full bit-for-bit reproducibility from these fields alone.

## Split and leakage policy

1. Freeze the official split before prompt or threshold tuning.
2. Tune on training/development data only; reserve the official test split for final evaluation.
3. Group related prompts, source documents and paraphrases before splitting to reduce leakage.
4. Keep prediction IDs stable and report missing/extra IDs.
5. Do not use benchmark gold labels as retrieval context or prompt content.
6. Record every failed, partial or interrupted run; do not silently discard failures.

## Reproducibility checklist

- [ ] Dataset release and licence checked.
- [ ] Dataset and prediction hashes recorded.
- [ ] Exact split and scored sample IDs preserved.
- [ ] Model/provider and verifier independence recorded.
- [ ] Prompt, retrieval and decoding configuration versioned.
- [ ] Commit SHA and software environment recorded.
- [ ] Metrics include denominator, exclusions and missing predictions.
- [ ] Raw outputs and aggregate results saved separately.
- [ ] No secrets or personal information included.
