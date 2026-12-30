"""Build a local FEVER Wikipedia sentence index while preserving official evidence IDs.

The source archive is the official June 2017 FEVER wiki-pages.zip. This index
is a lexical BM25 retrieval baseline, not a semantic retriever or verifier.
"""
import argparse
import json
import sqlite3
import zipfile
from pathlib import Path


def iter_sentences(archive_path):
    with zipfile.ZipFile(archive_path) as archive:
        members = [name for name in archive.namelist()
                   if name.lower().endswith((".jsonl", ".json")) and not name.endswith("/")]
        for member in members:
            with archive.open(member) as source:
                for line_number, raw_line in enumerate(source, 1):
                    if not raw_line.strip():
                        continue
                    try:
                        page = json.loads(raw_line)
                    except (UnicodeDecodeError, json.JSONDecodeError) as error:
                        raise ValueError(f"{member}:{line_number}: invalid JSON: {error}") from error
                    title = str(page.get("id") or page.get("title") or "").strip()
                    raw_sentences = page.get("lines", "")
                    if not title or not isinstance(raw_sentences, str):
                        continue
                    for raw_sentence in raw_sentences.splitlines():
                        sentence_id, separator, sentence_text = raw_sentence.partition("\t")
                        if not separator:
                            continue
                        try:
                            sentence_id = int(sentence_id)
                        except ValueError:
                            continue
                        sentence_text = sentence_text.strip()
                        if sentence_text:
                            yield title, sentence_id, sentence_text


def build_index(archive_path, database_path, batch_size=5000):
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    if database_path.exists():
        database_path.unlink()
    db = sqlite3.connect(database_path)
    try:
        db.execute("CREATE TABLE fever_sentences (page_title TEXT NOT NULL, sentence_id INTEGER NOT NULL, text TEXT NOT NULL, PRIMARY KEY(page_title, sentence_id))")
        db.execute("CREATE VIRTUAL TABLE fever_search USING fts5(page_title UNINDEXED, sentence_id UNINDEXED, text, tokenize='unicode61')")
        batch = []
        count = 0
        for title, sentence_id, sentence_text in iter_sentences(archive_path):
            batch.append((title, sentence_id, sentence_text))
            if len(batch) >= batch_size:
                db.executemany("INSERT OR REPLACE INTO fever_sentences VALUES (?,?,?)", batch)
                db.executemany("INSERT INTO fever_search VALUES (?,?,?)", batch)
                count += len(batch)
                batch.clear()
                db.commit()
        if batch:
            db.executemany("INSERT OR REPLACE INTO fever_sentences VALUES (?,?,?)", batch)
            db.executemany("INSERT INTO fever_search VALUES (?,?,?)", batch)
            count += len(batch)
            db.commit()
        db.execute("CREATE INDEX fever_page_idx ON fever_sentences(page_title)")
        db.commit()
        return count
    finally:
        db.close()


def search(database_path, query, limit=5):
    if not query.strip() or limit < 1 or limit > 100:
        raise ValueError("Query must be non-empty and limit must be between 1 and 100.")
    db = sqlite3.connect(database_path)
    db.row_factory = sqlite3.Row
    try:
        rows = db.execute("""
            SELECT page_title, CAST(sentence_id AS INTEGER) AS sentence_id, text,
                   bm25(fever_search) AS score
            FROM fever_search WHERE fever_search MATCH ?
            ORDER BY score LIMIT ?
        """, (query, limit)).fetchall()
        return [dict(row) for row in rows]
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--database", type=Path, default=Path("backend/data/public_benchmarks/fever/wiki_sentences.sqlite"))
    parser.add_argument("--batch-size", type=int, default=5000)
    parser.add_argument("--query", help="Optional smoke query after indexing.")
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()
    if args.batch_size < 1:
        parser.error("--batch-size must be positive")
    count = build_index(args.archive, args.database, args.batch_size)
    result = {"database": str(args.database), "indexed_sentences": count}
    if args.query:
        result["sample_results"] = search(args.database, args.query, args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
