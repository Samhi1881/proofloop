# Public benchmark protocol

This protocol evaluates ProofLoop against original public datasets. The repository stores evaluation code and small synthetic unit fixtures; downloaded benchmark files and prediction artifacts stay outside Git.

## Selected datasets

| Dataset | Official source | Intended evaluation |
|---|---|---|
| FEVER | https://fever.ai/dataset/fever.html | Three-way claim verdict and evidence-set retrieval |
| RAGTruth | https://github.com/ParticleMedia/RAGTruth | Hallucination detection at response-case and character-span level |
| HaluEval | https://github.com/RUCAIBox/HaluEval | Paired correct/hallucinated answer recognition |
| FEVEROUS (extension) | https://fever.ai/dataset/feverous.html | Text plus table-cell evidence reasoning; separate adapter required |

FEVER has SUPPORTS, REFUTES and NOT ENOUGH INFO labels. Its evidence annotations are sets of `(Wikipedia page title, sentence ID)` pairs (the first two tuple fields are annotation bookkeeping and are not scored). A prediction receives evidence credit only when it recovers at least one complete gold evidence set. For NEI, there is no required evidence set; the verdict must be correct. RAGTruth supplies response-level records and human-labelled character offsets for hallucinated spans. HaluEval task-specific QA, dialogue and summarization files provide a reference answer and a generated hallucinated counterpart.

## Data handling

1. Download original files from official dataset repositories/pages.
2. Record dataset release, source URL, download date, file SHA-256, split and licence in the experiment manifest.
3. Keep raw files under backend/data/public_benchmarks/ (ignored by Git); never commit datasets.
4. Preserve official test splits. Do not tune prompts, thresholds, retrieval settings or model selection against test data.
5. Keep predictions in JSONL with stable official sample IDs. Report missing prediction IDs and scored sample counts.
6. Store raw model outputs and ProofLoop intermediate claims/evidence separately from final predictions.

## Download the official files

From the repository root (PowerShell):

~~~powershell
python backend/scripts/download_public_benchmarks.py --datasets all
# Optional: include the large FEVER Wikipedia dump for evidence retrieval
python backend/scripts/download_public_benchmarks.py --datasets fever --include-fever-wiki
~~~

The downloader stores files locally under backend/data/public_benchmarks/ and writes download_manifest.json with source URLs, byte counts and SHA-256 hashes. The default command skips the large FEVER Wikipedia ZIP; opt in with `--include-fever-wiki`. The raw files are ignored by Git. To fetch only one dataset, replace all with fever, ragtruth or halueval.

The current acquisition set is deliberately a manageable pilot:
- FEVER shared_task_dev.jsonl: primary labelled FEVER development benchmark (19,998 claims). Use paper_dev.jsonl only for reproducing the original paper's split-level results or a smaller smoke pilot. Neither is the hidden official test set. The optional wiki-pages.zip corpus is required for faithful FEVER evidence retrieval and page/sentence-ID scoring.
- RAGTruth response.jsonl and source_info.jsonl: use the official row-level split field and score test only for final reporting.
- HaluEval qa_data.json: QA task pilot. Dialogue and summarization are optional follow-on downloads; the scorer supports their paired field formats once those files are present.

For final publication, pin upstream Git commit/release identifiers in addition to the download manifest. Do not overwrite an existing file without --force.

## Prediction contracts

The scorer is backend/scripts/evaluate_public_benchmarks.py. It is model-agnostic and does not make provider calls. First run ProofLoop and export predictions in these formats.

### FEVER

Gold input: official labelled FEVER JSONL. Use `shared_task_dev.jsonl` (19,998 labelled claims) as the primary development benchmark. Use `paper_dev.jsonl` only for paper-protocol reproduction or a smaller smoke pilot. Both are development data, not the hidden test set. For evidence-aware evaluation, download and index the official `wiki-pages.zip` corpus; do not claim FEVER evidence retrieval results from claim-only inference. Prediction JSONL:

~~~json
{"id": 123, "predicted_label": "SUPPORTS", "predicted_evidence": [["Page_Title", 4]]}
~~~

predicted_evidence contains [Wikipedia page title, sentence index] pairs. Verdict labels are SUPPORTS, REFUTES, NOT ENOUGH INFO. The report includes verdict accuracy/macro-F1, evidence-complete accuracy, and FEVER score (correct label plus a complete evidence set; NOT ENOUGH INFO requires the correct label).

Example:

~~~powershell
python backend/scripts/evaluate_public_benchmarks.py --benchmark fever --gold backend/data/public_benchmarks/fever/shared_task_dev.jsonl --predictions backend/data/public_benchmarks/predictions/fever-proofloop.jsonl --split shared_task_dev --model proofloop-sarvam-nemotron --output backend/data/public_benchmarks/results/fever-proofloop.json
~~~

### RAGTruth

Gold input: official response.jsonl. The scorer filters rows by the requested official `split` field (default `test`; use `--split all` only for exploratory analysis). Prediction JSONL:

~~~json
{"id": "response-id", "predicted_spans": [{"start": 12, "end": 31}]}
~~~

Offsets are character offsets into the exact original response string, using Python zero-based, end-exclusive convention. Do not normalize, trim or rewrite the response before applying offsets. The report includes character-level span precision/recall/F1 and response-level hallucination classification.

Example:

~~~powershell
python backend/scripts/evaluate_public_benchmarks.py --benchmark ragtruth --gold backend/data/public_benchmarks/ragtruth/response.jsonl --predictions backend/data/public_benchmarks/predictions/ragtruth-proofloop.jsonl --split test --model proofloop-sarvam-nemotron --output backend/data/public_benchmarks/results/ragtruth-proofloop.json
~~~

### HaluEval

Gold input: one official task JSON file (qa_data.json, dialogue_data.json, or summarization_data.json). Prediction JSONL contains one record per original example, with the same id (or stable row index if the release has no ID) and two decisions:

~~~json
{"id": "example-id", "right_answer_hallucination": "NO", "hallucinated_answer_hallucination": "YES"}
~~~

For dialogue use right_response_hallucination and hallucinated_response_hallucination; for summarization use right_summary_hallucination and hallucinated_summary_hallucination. Labels are YES or NO.

Example:

~~~powershell
python backend/scripts/evaluate_public_benchmarks.py --benchmark halueval --task qa --gold backend/data/public_benchmarks/halueval/qa_data.json --predictions backend/data/public_benchmarks/predictions/halueval-qa-proofloop.jsonl --split official_task_qa --model proofloop-sarvam-nemotron --output backend/data/public_benchmarks/results/halueval-qa-proofloop.json
~~~

## Baselines and fair comparison

Run all systems on exactly the same official sample IDs and split:
- BM25-only retrieval + the same verdict policy.
- Dense retrieval (when configured) + the same verdict policy.
- Hybrid BM25+dense retrieval + reranking (when configured).
- Target-model-only judgement without the independent verifier.
- Full ProofLoop pipeline with independent verifier and evidence traceability.

Use the same model versions, prompts, retrieval corpus, candidate limits, token budgets and thresholds wherever the comparison permits. Record unavoidable differences. Do not describe a different model's output as an ablation of ProofLoop.

## Metrics and reporting

- Classification: accuracy, per-class precision/recall/F1, macro-F1 and confusion matrix.
- FEVER: evidence-complete accuracy and FEVER score, in addition to verdict metrics.
- RAGTruth: character-span precision/recall/F1 and response-level classification.
- HaluEval: paired answer hallucination-detection accuracy, macro-F1 and confusion matrix.
- Operational: latency, token usage, provider/model, error count and cost where available.
- Report dataset version, official split, scored N, missing IDs, prediction coverage and confidence intervals. Bootstrap confidence intervals by source/question group, not by individual span.
- Do not combine scores across datasets into one headline accuracy. They measure different tasks and annotation schemes.

## Important limitations

The scoring harness is implemented, but no public benchmark result is claimed until predictions have actually been generated by ProofLoop and scored. FEVEROUS is a future extension; the current script does not yet parse FEVEROUS table-cell evidence. These English-language datasets do not establish Indian-language or code-mixed performance. That requires a separately sourced and human-reviewed evaluation set.


## FEVER corpus indexing

After downloading the official archive, build the local sentence index:

~~~powershell
python backend/scripts/prepare_fever_corpus.py --archive backend/data/public_benchmarks/fever/wiki-pages.zip --database backend/data/public_benchmarks/fever/wiki_sentences.sqlite
~~~

The index preserves each official `(page_title, sentence_id)` pair and exposes a lexical SQLite FTS5/BM25 search helper. It is a retrieval baseline and corpus-preparation component only; it does not call a model, verify claims, or by itself generate a FEVER prediction file. Validate retrieved evidence IDs before connecting it to the independent-verifier pipeline.

## FEVER evidence-corpus requirement

The official `wiki-pages.zip` file contains the preprocessed June 2017 Wikipedia pages used by the benchmark. Download it with `--include-fever-wiki` when preparing evidence-aware runs. The inference adapter must preserve the official page title and sentence index for every retrieved evidence item. If the corpus is unavailable, run only a clearly labelled verdict-only pilot and omit evidence-complete accuracy and FEVER score; do not substitute unrelated live web search results and call them official FEVER evidence.
