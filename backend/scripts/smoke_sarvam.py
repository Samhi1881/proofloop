"""Run a real Sarvam-backed ProofLoop smoke test against a running API.

Start the backend with SARVAM_API_KEY configured, then run:
    python backend/scripts/smoke_sarvam.py
Optional:
    PROOFLOOP_API_URL=http://127.0.0.1:8000
"""

import os
import sys

import httpx


API_URL = os.getenv("PROOFLOOP_API_URL", "http://127.0.0.1:8000").rstrip("/")
TIMEOUT = httpx.Timeout(150.0, connect=10.0)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise RuntimeError(message)


def main() -> int:
    with httpx.Client(timeout=TIMEOUT) as client:
        status_response = client.get(f"{API_URL}/api/v1/providers/status")
        status_response.raise_for_status()
        status = status_response.json()
        require(status.get("provider") == "sarvam", "The API is not configured to use Sarvam.")
        require(status.get("configured") is True, "Sarvam is not configured. Set SARVAM_API_KEY and OPENAI_MODEL.")

        evidence_response = client.post(
            f"{API_URL}/api/v1/evidence",
            json={
                "title": "ProofLoop Sarvam smoke-test reference",
                "publisher": "ProofLoop local smoke test",
                "language": "English",
                "source_type": "smoke_test",
                "licence": "test-fixture",
                "text": (
                    "Paris is the capital of France. Paris is the largest city in France "
                    "and is located on the River Seine."
                ),
            },
        )
        evidence_response.raise_for_status()

        check_response = client.post(
            f"{API_URL}/api/v1/checks",
            json={
                "question": "What is the capital of France?",
                "language": "English",
            },
        )
        check_response.raise_for_status()
        result = check_response.json()
        require(bool(result.get("answer", "").strip()), "The target model returned an empty answer.")
        require(bool(result.get("run_id")), "The API did not return a persisted model-run ID.")
        require(result.get("claim_count", 0) > 0, "No atomic claims were extracted from the model response.")

        runs_response = client.get(f"{API_URL}/api/v1/experiments/{result['experiment_id']}/runs")
        runs_response.raise_for_status()
        runs = runs_response.json().get("items", [])
        saved_run = next((item for item in runs if item.get("id") == result["run_id"]), None)
        require(saved_run is not None, "The target response was not found in persisted model runs.")
        require(saved_run.get("provider") == "sarvam", "Persisted run metadata does not identify Sarvam.")
        require(saved_run.get("status") == "SUCCEEDED", "The persisted target-model run did not succeed.")

        claims_response = client.get(f"{API_URL}/api/v1/experiments/{result['experiment_id']}/claims")
        claims_response.raise_for_status()
        saved_claims = claims_response.json().get("items", [])
        require(len(saved_claims) >= result["claim_count"], "Extracted claims were not persisted.")

        print("Sarvam live smoke test: PASS")
        print(f"Provider/model: {saved_run['provider']} / {saved_run['model']}")
        print(f"Experiment: {result['experiment_id']}")
        print(f"Persisted model run: {result['run_id']}")
        print(f"Persisted claims: {len(saved_claims)}")
        print(f"Verifier: {result.get('verifier_model')}")
        print(f"Verifier independence: {result.get('verifier_independence')}")
        print(f"Verification status: {result.get('verification_status')}")
        print("Note: verdicts remain provisional until human review.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (httpx.HTTPError, RuntimeError, KeyError) as exc:
        print(f"Sarvam live smoke test: FAIL — {exc}", file=sys.stderr)
        raise SystemExit(1)
