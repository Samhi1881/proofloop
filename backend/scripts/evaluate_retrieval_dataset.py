"""Evaluate retrieval on a user-supplied labelled JSON dataset."""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import reliability
from scripts.evaluate_retrieval import evaluate


def load_dataset(path):
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError("Dataset root must be a JSON object.")
    sources = payload.get("sources")
    queries = payload.get("queries")
    if not isinstance(sources, list) or not sources:
        raise ValueError("Dataset must contain a non-empty sources array.")
    if not isinstance(queries, list) or not queries:
        raise ValueError("Dataset must contain a non-empty queries array.")
    titles = set()
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            raise ValueError(f"Source {index} must be an object.")
        title, text = source.get("title"), source.get("text")
        if not isinstance(title, str) or not title.strip() or not isinstance(text, str) or len(text.strip()) < 30:
            raise ValueError(f"Source {index} needs a title and at least 30 text characters.")
        if title in titles:
            raise ValueError(f"Duplicate source title: {title}")
        titles.add(title)
    for index, query in enumerate(queries):
        if not isinstance(query, dict) or not isinstance(query.get("query"), str) or not query["query"].strip():
            raise ValueError(f"Query {index} needs non-empty query text.")
        relevant = query.get("relevant_titles")
        if not isinstance(relevant, list) or not relevant or not all(isinstance(title, str) and title in titles for title in relevant):
            raise ValueError(f"Query {index} needs relevant_titles that match source titles.")
    return sources, queries


def build_database(sources):
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE model_runs (id TEXT PRIMARY KEY)")
    reliability.ensure_schema(db)
    for source in sources:
        reliability.add_evidence(db, source["title"], source["text"], language=source.get("language", "unknown"))
    db.commit()
    return db


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dataset", type=Path, help="JSON file containing sources and labelled queries")
    parser.add_argument("--k", type=int, default=5)\n    parser.add_argument("--filter-source-language", action="store_true",\n                        help="Restrict each query to sources tagged with the same language (monolingual evaluation only).")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be at least 1")
    try:
        sources, queries = load_dataset(args.dataset)
        result = evaluate(build_database(sources), queries, args.k,\n                          filter_source_language=args.filter_source_language)
    except (ValueError, json.JSONDecodeError) as error:
        parser.error(str(error))
    result["benchmark_type"] = "user-supplied labelled dataset"\n    result["retrieval_scope"] = ("monolingual_source_filter" if args.filter_source_language\n                                 else "cross_language_candidate_pool")
    result["source_count"] = len(sources)
    result["per_language"] = {}
    languages = sorted({item.get("language") or "unspecified" for item in queries})
    for language in languages:
        language_queries = [
            item for item in queries
            if (item.get("language") or "unspecified") == language
        ]
        language_result = evaluate(build_database(sources), language_queries, args.k,\n                                       filter_source_language=args.filter_source_language)
        result["per_language"][language] = language_result["summary"]
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
