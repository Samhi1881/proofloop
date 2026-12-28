import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.evaluate_retrieval_dataset import load_dataset, build_database
from scripts.evaluate_retrieval import evaluate


def test_external_dataset_loader_validates_and_evaluates(tmp_path):
    path = tmp_path / "labels.json"
    path.write_text(json.dumps({
        "sources": [
            {"title": "Water", "language": "English", "text": "Boiling drinking water can reduce many harmful microorganisms in water."},
            {"title": "Trees", "language": "English", "text": "Trees absorb carbon dioxide and store carbon in their biomass."}
        ],
        "queries": [
            {"query": "Does boiling water reduce microorganisms?", "language": "English", "relevant_titles": ["Water"]},
            {"query": "Do trees absorb carbon dioxide?", "language": "English", "relevant_titles": ["Trees"]}
        ]
    }), encoding="utf-8")
    sources, queries = load_dataset(path)
    result = evaluate(build_database(sources), queries, k=2)
    assert result["summary"]["query_count"] == 2
    assert result["summary"]["mean_recall@2"] == 1.0


def test_external_dataset_rejects_unknown_relevant_title(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({
        "sources": [{"title": "Water", "text": "Boiling drinking water can reduce harmful microorganisms."}],
        "queries": [{"query": "water?", "relevant_titles": ["Missing"]}]
    }), encoding="utf-8")
    try:
        load_dataset(path)
        assert False, "Expected invalid relevant title to be rejected"
    except ValueError as error:
        assert "relevant_titles" in str(error)
