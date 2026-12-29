# ProofLoop live demo runbook

This is the repeatable presenter workflow for the local Sarvam + independent-verifier setup. It uses real provider calls and persisted records. A factual failure is not guaranteed: never alter a live response, verdict, evidence passage or review to manufacture a Failure Card.

## 1. Start and preflight (Windows PowerShell)

From the repository root, use two terminals.

**Terminal A — backend**
```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --port 8000
```

**Terminal B — frontend**
```powershell
cd frontend
npm run dev
```

Open http://localhost:3000. The frontend defaults to the local API at http://127.0.0.1:8001. API docs are at http://127.0.0.1:8001/docs.

In a third terminal, from the repository root:
```powershell
.\scripts\demo-preflight.ps1
```

The preflight checks API health, frontend reachability, target provider configuration, independent-verifier configuration and whether the evidence library has at least one source. It never prints credentials.

## 2. Prepare the evidence library

Use a source you are authorised to reproduce. Prefer a short, authoritative source with explicit facts, a publisher, source URL, language and licence. Paste the actual source text into **Evidence explorer** and save it. The application indexes user-provided text; it does not crawl the URL.

For a predictable first walkthrough, use an official reference whose text directly answers a simple factual question. Verify the passage is returned by the Evidence explorer search before running the model. Avoid using a source that merely mentions the topic without supporting the exact claim.

## 3. Run the live check

1. Choose the **Ananya / Student** workspace when the persona chooser appears.
2. Open **Check** (or the quick-check panel on the overview).
3. Ask a factual question covered by the evidence you just indexed.
4. Start the check and wait for the real target model and verifier calls to finish.
5. Show the generated answer, latency, verifier model and provider-independence label.
6. Open **Claim verification**. Select a claim and inspect its exact response quote, retrieved evidence passages, source metadata, rationale and provisional verdict.

A verifier verdict is not a human label. A verdict without cited evidence must remain insufficient; a correct-looking answer is not proof that the evidence supports it.

## 4. Human review and Failure Card

1. Enter a reviewer label and a short rationale.
2. For each claim, compare the claim with the actual cited passage and choose **CONFIRMED**, **OVERTURNED**, or **UNCLEAR** as appropriate.
3. Only a human-confirmed contradicted claim should create a Failure Card.
4. Open **Failure cards** and inspect the stored original response, claim and evidence trail.

If the live target answer is correct, or no claim is genuinely contradicted by the cited source, do not force a Failure Card. Demonstrate the review path by recording the correct human outcome. Use a separately labelled recorded case only if one exists and its provenance is visible.

## 5. Correction and retest

For a genuinely confirmed Failure Card:

1. Open the card and request a correction draft.
2. Inspect the draft and its evidence before accepting it.
3. Run the retest with the configured separate verifier.
4. Show the persisted retest result and model/provider metadata.

A retest marked SUPPORTED is the configured verifier's assessment, not a formal guarantee. Keep the original failure, correction and retest linked in the explanation.

## 6. What to show the judges

- **Problem:** fluent model responses can contain individual unsupported or contradicted claims.
- **Innovation:** ProofLoop turns a response into inspectable atomic claims, evidence links, review decisions and reusable failure records.
- **GenAI:** Sarvam is the live target; the separately configured verifier assesses claims against retrieved evidence.
- **Feasibility:** each step is backed by API records and SQLite persistence.
- **Human-centred design:** provisional machine decisions can be confirmed, overturned or marked unclear by a reviewer.
- **Impact:** a confirmed Failure Card can inform a grounded correction and later regression tests.

## 7. Claims we must not make

- BM25 + character-trigram retrieval is not dense semantic retrieval or a web crawler.
- Language selection and the language registry do not prove language quality. Report languages as NOT TESTED until there are human-reviewed evaluation records.
- A separate model/provider is separation of providers, not independent scientific validation of the verifier.
- Software tests and one live smoke test are not benchmark accuracy. Do not claim held-out precision, recall, F1, multilingual performance or superiority without a labelled test set and measured results.

## Troubleshooting

- **API offline:** check Terminal A and http://127.0.0.1:8001/health.
- **Provider not configured:** check the backend's effective environment. Root `.env` is loaded before `backend/.env`; existing root values can take precedence. Restart uvicorn after changing environment values.
- **Verifier not independent:** check all four `PROOFLOOP_VERIFIER_*` settings in the environment actually loaded by the backend, then restart it.
- **No evidence retrieved:** confirm the source text was saved, then search using distinctive words from the claim. BM25 is lexical; it will not infer semantic equivalence.
- **No Failure Card:** this is a valid outcome when no contradiction is established. Never fabricate one for the presentation.
