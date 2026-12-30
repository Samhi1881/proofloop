import importlib.util
import json
import sqlite3
import zipfile
from pathlib import Path


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prepare_fever_corpus.py"
SPEC = importlib.util.spec_from_file_location("prepare_fever_corpus", SCRIPT)
fever = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fever)


def make_archive(path):
    page = {
        "id": "Example_Page",
        "lines": "0\tThe Example Page describes a blue river.\n1\tIt was published in 2017.\n"
    }
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("wiki-pages/example.jsonl", json.dumps(page) + "\n")


def test_build_index_preserves_official_page_and_sentence_ids(tmp_path):
    archive = tmp_path / "wiki.zip"
    database = tmp_path / "fever.sqlite"
    make_archive(archive)

    count = fever.build_index(archive, database, batch_size=1)

    assert count == 2
    rows = fever.search(database, "blue river", limit=3)
    assert rows
    assert rows[0]["page_title"] == "Example_Page"
    assert rows[0]["sentence_id"] == 0


def test_search_rejects_empty_query_and_invalid_limit(tmp_path):
    archive = tmp_path / "wiki.zip"
    database = tmp_path / "fever.sqlite"
    make_archive(archive)
    fever.build_index(archive, database)

    try:
        fever.search(database, " ", 5)
        assert False, "empty query should fail"
    except ValueError:
        pass
    try:
        fever.search(database, "river", 0)
        assert False, "invalid limit should fail"
    except ValueError:
        pass
