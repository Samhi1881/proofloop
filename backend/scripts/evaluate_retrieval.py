"""Run a small, explicitly hand-labelled retrieval smoke benchmark.

This fixture is for regression diagnostics only. It is not a production or
multilingual retrieval-quality benchmark.
"""
import argparse
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import reliability


FIXTURE = [
    {
        "title": "Water safety",
        "language": "English",
        "text": "Boiling water can kill many disease-causing microorganisms. Store treated drinking water in clean, covered containers to reduce contamination."
    },
    {
        "title": "Handwashing",
        "language": "English",
        "text": "Wash hands with soap and clean running water. Handwashing helps remove germs and reduce the spread of infectious diseases."
    },
    {
        "title": "Climate and trees",
        "language": "English",
        "text": "Trees absorb carbon dioxide during photosynthesis and store carbon in their biomass. Forest protection can contribute to climate mitigation."
    },
    {
        "title": "Diabetes care",
        "language": "English",
        "text": "Diabetes is managed through an individual care plan that may include nutrition, physical activity, monitoring, and prescribed medicines."
    },
    {
        "title": "Hindi water safety",
        "language": "Hindi",
        "text": "स्वच्छ पेयजल स्वास्थ्य के लिए महत्वपूर्ण है। पानी को उबालने से कई रोग पैदा करने वाले सूक्ष्मजीव नष्ट हो सकते हैं।"
    },
    {
        "title": "Air quality",
        "language": "English",
        "text": "Air pollution includes harmful particles and gases. Reducing emissions from transport and industry can improve air quality."
    },
]

QUERIES = [
    {"query": "Does boiling drinking water reduce microorganisms?", "language": "English", "relevant_titles": ["Water safety"]},
    {"query": "How does washing hands with soap reduce infection spread?", "language": "English", "relevant_titles": ["Handwashing"]},
    {"query": "Do trees absorb carbon dioxide and store carbon?", "language": "English", "relevant_titles": ["Climate and trees"]},
    {"query": "What practices are used to manage diabetes?", "language": "English", "relevant_titles": ["Diabetes care"]},
    {"query": "स्वच्छ पेयजल और पानी उबालने से स्वास्थ्य को क्या लाभ है?", "language": "Hindi", "relevant_titles": ["Hindi water safety"]},
]


def reciprocal_rank(ranked_titles, relevant_titles):
    relevant = set(relevant_titles)
    for index, title in enumerate(ranked_titles, start=1):
        if title in relevant:
            return 1.0 / index
    return 0.0


def dcg_at_k(ranked_titles, relevant_titles, k):
    relevant = set(relevant_titles)
    score = 0.0
    for index, title in enumerate(ranked_titles[:k], start=1):
        if title in relevant:
            score += 1.0 / __import__("math").log2(index + 1)
    return score


def evaluate(db, queries, k=5, filter_source_language=True):
    rows = []
    for item in queries:
        results = reliability.retrieve_bm25(
            db, item["query"], limit=k,\n            language=item.get("language") if filter_source_language else None
        )
        titles = [result["title"] for result in results]
        relevant = item["relevant_titles"]
        hit_count = len(set(titles) & set(relevant))
        recall = hit_count / len(set(relevant)) if relevant else 0.0
        ideal = sum(1.0 / __import__("math").log2(index + 2)
                    for index in range(min(len(set(relevant)), k)))
        ndcg = dcg_at_k(titles, relevant, k) / ideal if ideal else 0.0
        rows.append({
            "query": item["query"],
            "relevant_titles": relevant,
            "ranked_titles": titles,
            f"recall@{k}": recall,
            "reciprocal_rank": reciprocal_rank(titles, relevant),
            f"ndcg@{k}": ndcg,
        })
    count = len(rows)
    summary = {
        "query_count": count,
        f"mean_recall@{k}": round(sum(row[f"recall@{k}"] for row in rows) / count, 4) if count else 0.0,
        "mrr": round(sum(row["reciprocal_rank"] for row in rows) / count, 4) if count else 0.0,
        f"mean_ndcg@{k}": round(sum(row[f"ndcg@{k}"] for row in rows) / count, 4) if count else 0.0,
    }
    return {"benchmark_type": "small hand-labelled regression fixture", "summary": summary, "queries": rows}


def build_database():
    db = sqlite3.connect(":memory:")
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE model_runs (id TEXT PRIMARY KEY)")
    reliability.ensure_schema(db)
    for item in FIXTURE:
        reliability.add_evidence(
            db, item["title"], item["text"], language=item["language"]
        )
    db.commit()
    return db


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if args.k < 1:
        parser.error("--k must be at least 1")
    db = build_database()
    result = evaluate(db, QUERIES, args.k)
    rendered = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered + "\n", encoding="utf-8")
    print(rendered)


if __name__ == "__main__":
    main()
