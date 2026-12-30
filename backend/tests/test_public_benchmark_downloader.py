import importlib.util
import io
from pathlib import Path
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "download_public_benchmarks.py"
SPEC = importlib.util.spec_from_file_location("download_benchmarks", SCRIPT)
downloader = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(downloader)


def test_download_writes_file_and_sha256(tmp_path):
    response = io.BytesIO(b"benchmark bytes")
    response.__enter__ = lambda: response
    response.__exit__ = lambda *args: None
    with patch.object(downloader.urllib.request, "urlopen", return_value=response):
        result = downloader.download("https://example.org/data.jsonl", tmp_path / "data.jsonl")
    assert result["status"] == "downloaded"
    assert (tmp_path / "data.jsonl").read_bytes() == b"benchmark bytes"
    assert len(result["sha256"]) == 64


def test_download_reuses_existing_file_without_force(tmp_path):
    destination = tmp_path / "existing.jsonl"
    destination.write_text("already downloaded", encoding="utf-8")
    with patch.object(downloader.urllib.request, "urlopen") as mocked:
        result = downloader.download("https://example.org/data.jsonl", destination)
    mocked.assert_not_called()
    assert result["status"] == "already_present"
