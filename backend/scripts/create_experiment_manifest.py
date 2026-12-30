"""Create a non-secret reproducibility manifest for an already completed run."""
import argparse
import hashlib
import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git_commit():
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True,
            text=True, timeout=5
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def build_manifest(args):
    dataset = Path(args.dataset)
    predictions = Path(args.predictions)
    if not dataset.is_file():
        raise ValueError(f"Dataset file does not exist: {dataset}")
    if not predictions.is_file():
        raise ValueError(f"Prediction file does not exist: {predictions}")
    if not args.dataset_name.strip() or not args.dataset_version.strip():
        raise ValueError("Dataset name and version are required.")
    if not args.provider.strip() or not args.model.strip():
        raise ValueError("Target provider and model are required.")
    return {
        "schema_version": 1,
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "run_id": args.run_id,
        "dataset": {
            "name": args.dataset_name,
            "version": args.dataset_version,
            "split": args.split,
            "path": str(dataset),
            "sha256": sha256(dataset),
            "bytes": dataset.stat().st_size,
        },
        "predictions": {
            "path": str(predictions),
            "sha256": sha256(predictions),
            "bytes": predictions.stat().st_size,
        },
        "target": {"provider": args.provider, "model": args.model},
        "verifier": {"provider": args.verifier_provider, "model": args.verifier_model},
        "configuration": {
            "prompt_version": args.prompt_version,
            "retrieval_method": args.retrieval_method,
            "top_k": args.top_k,
            "seed": args.seed,
            "notes": args.notes,
        },
        "software": {"git_commit": git_commit()},
        "integrity_note": (
            "Hashes identify the supplied files. This manifest does not verify "
            "that the supplied model, provider, prompt or configuration values "
            "match the actual inference run."
        ),
        "secrets_policy": "Do not add API keys, tokens, cookies or authorization headers.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", required=True)
    parser.add_argument("--predictions", required=True)
    parser.add_argument("--dataset-name", required=True)
    parser.add_argument("--dataset-version", required=True)
    parser.add_argument("--split", required=True)
    parser.add_argument("--provider", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--verifier-provider", default="")
    parser.add_argument("--verifier-model", default="")
    parser.add_argument("--prompt-version", default="unspecified")
    parser.add_argument("--retrieval-method", default="unspecified")
    parser.add_argument("--top-k", type=int, default=None)
    parser.add_argument("--seed", type=int, default=None)
    parser.add_argument("--run-id", default="")
    parser.add_argument("--notes", default="")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    if args.top_k is not None and args.top_k < 1:
        parser.error("--top-k must be positive.")
    try:
        manifest = build_manifest(args)
    except ValueError as error:
        parser.error(str(error))
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(manifest, indent=2) + "\\n", encoding="utf-8")
    print(json.dumps({"manifest": str(output), "dataset_sha256": manifest["dataset"]["sha256"],
                      "prediction_sha256": manifest["predictions"]["sha256"]}, indent=2))


if __name__ == "__main__":
    main()
