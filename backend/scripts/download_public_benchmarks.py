"""Download official public benchmark files into the ignored local data directory."""
import argparse
import hashlib
import json
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

SOURCES = {
    "fever": {
        "paper_dev.jsonl": "https://fever.ai/download/fever/paper_dev.jsonl",
    },
    "ragtruth": {
        "response.jsonl": "https://raw.githubusercontent.com/ParticleMedia/RAGTruth/main/dataset/response.jsonl",
        "source_info.jsonl": "https://raw.githubusercontent.com/ParticleMedia/RAGTruth/main/dataset/source_info.jsonl",
    },
    "halueval": {
        "qa_data.json": "https://raw.githubusercontent.com/RUCAIBox/HaluEval/main/data/qa_data.json",
    },
}


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url, destination, force=False):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        return {"path": str(destination), "url": url, "sha256": sha256(destination),
                "status": "already_present"}
    request = urllib.request.Request(url, headers={"User-Agent": "ProofLoop-Benchmark-Downloader/1.0"})
    temporary = destination.with_suffix(destination.suffix + ".part")
    try:
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open("wb") as output:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                output.write(chunk)
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise
    return {"path": str(destination), "url": url, "sha256": sha256(destination),
            "bytes": destination.stat().st_size, "status": "downloaded"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("backend/data/public_benchmarks"))
    parser.add_argument("--datasets", nargs="+", choices=[*SOURCES, "all"], default=["all"])
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    selected = list(SOURCES) if "all" in args.datasets else args.datasets
    records = []
    for dataset in selected:
        for filename, url in SOURCES[dataset].items():
            records.append({"dataset": dataset, **download(url, args.root / dataset / filename, args.force)})
    manifest = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "purpose": "Local benchmark acquisition manifest; record the upstream release/commit when pinning a formal experiment.",
        "datasets": records,
        "warning": "Do not commit downloaded benchmark files. Verify the dataset licence and official split before publication."
    }
    manifest_path = args.root / "download_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"manifest": str(manifest_path), "downloads": records}, indent=2))


if __name__ == "__main__":
    main()
