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



def test_cli_reports_metrics_per_language(tmp_path):
    import subprocess
    import sys

    path = tmp_path / "mixed.json"
    path.write_text(json.dumps({
        "sources": [
            {"title": "Water", "language": "English", "text": "Boiling drinking water can reduce many harmful microorganisms in water."},
            {"title": "Hindi water", "language": "Hindi", "text": "स्वच्छ पेयजल स्वास्थ्य के लिए महत्वपूर्ण है। पानी उबालने से रोग पैदा करने वाले सूक्ष्मजीव नष्ट हो सकते हैं।"}
        ],
        "queries": [
            {"query": "Does boiling water reduce microorganisms?", "language": "English", "relevant_titles": ["Water"]},
            {"query": "स्वच्छ पेयजल और पानी उबालने से क्या लाभ है?", "language": "Hindi", "relevant_titles": ["Hindi water"]}
        ]
    }), encoding="utf-8")
    completed = subprocess.run(
        [sys.executable, "scripts/evaluate_retrieval_dataset.py", str(path), "--k", "2"],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, check=True
    )
    result = json.loads(completed.stdout)
    assert result["per_language"]["English"]["query_count"] == 1
    assert result["per_language"]["Hindi"]["query_count"] == 1



def test_dataset_evaluation_does_not_filter_sources_by_query_language_by_default(tmp_path):
    path = tmp_path / "cross-language.json"
    path.write_text(json.dumps({
        "sources": [
            {"title": "Hindi water", "language": "Hindi",
             "text": "स्वच्छ पेयजल स्वास्थ्य के लिए महत्वपूर्ण है। पानी उबालने से रोग पैदा करने वाले सूक्ष्मजीव नष्ट हो सकते हैं।"}
        ],
        "queries": [
            {"query": "स्वच्छ पेयजल पानी उबालने से लाभ", "language": "English",
             "relevant_titles": ["Hindi water"]}
        ]
    }), encoding="utf-8")
    sources, queries = load_dataset(path)
    result = evaluate(build_database(sources), queries, k=1, filter_source_language=False)
    assert result["queries"][0]["ranked_titles"] == ["Hindi water"]
