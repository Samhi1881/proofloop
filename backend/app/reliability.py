"""Evidence-grounded claim review primitives for ProofLoop.

The retrieval implementation is deliberately transparent BM25 over user-curated
source passages. It does not pretend to be a multilingual dense retriever.
"""
import math
import re
from difflib import SequenceMatcher
import sqlite3
import unicodedata
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4


def now():
    return datetime.now(timezone.utc).isoformat()


def tokenise(value: str) -> list[str]:
    """Tokenise Unicode letters, numbers and combining marks without splitting Indic words."""
    tokens = []
    current = []
    for character in value.casefold():
        category = unicodedata.category(character)
        if category[0] in {"L", "N", "M"}:
            current.append(character)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


# Function words are not useful for deciding whether a passage is about a claim.
# This is a conservative guard for the English BM25 fallback, not a multilingual
# stopword model.
_RETRIEVAL_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by",
    "can", "could", "did", "do", "does", "for", "from", "had", "has", "have",
    "he", "her", "hers", "him", "his", "how", "i", "if", "in", "into", "is",
    "it", "its", "may", "might", "not", "of", "on", "or", "our", "ours",
    "she", "should", "so", "some", "such", "than", "that", "the", "their",
    "theirs", "them", "then", "there", "these", "they", "this", "those",
    "through", "to", "under", "up", "us", "was", "we", "were", "what",
    "when", "where", "which", "who", "why", "will", "with", "would", "you",
    "your", "yours",
}


def _meaningful_terms(value: str) -> set[str]:
    return {term for term in tokenise(value)
            if len(term) > 2 and term not in _RETRIEVAL_STOPWORDS}


def _has_meaningful_overlap(query: str, passage: str) -> bool:
    """Require lexical overlap or a close same-script match for a long content word."""
    query_terms = _meaningful_terms(query)
    passage_terms = _meaningful_terms(passage)
    if not query_terms or not passage_terms:
        return False
    overlap = query_terms.intersection(passage_terms)
    if len(overlap) >= 2 or any(len(term) >= 7 for term in overlap):
        return True

    # A single-character omission/substitution in a longer word should still
    # retrieve the passage. Restrict this to same-script terms of 7+ chars to
    # avoid broad fuzzy matches on short or unrelated words.
    for query_term in query_terms:
        if len(query_term) < 7:
            continue
        for passage_term in passage_terms:
            if len(passage_term) < 7:
                continue
            if unicodedata.name(query_term[0], "").split(" ")[0] != unicodedata.name(passage_term[0], "").split(" ")[0]:
                continue
            if SequenceMatcher(None, query_term, passage_term).ratio() >= 0.86:
                return True
    return False


def split_passages(text: str, max_chars: int = 900, overlap_chars: int = 120) -> list[str]:
    if max_chars < 100 or overlap_chars < 0 or overlap_chars >= max_chars:
        raise ValueError("Passage size must be at least 100 characters and overlap smaller than passage size.")
    paragraphs = [part.strip() for part in re.split(r"\n\s*\n", text) if part.strip()]
    passages = []

    def append_bounded(value: str):
        remaining = value.strip()
        while len(remaining) > max_chars:
            boundary = remaining.rfind(" ", 0, max_chars + 1)
            if boundary < max_chars // 2:
                boundary = max_chars
            chunk = remaining[:boundary].strip()
            if chunk:
                passages.append(chunk)
            next_start = max(1, boundary - overlap_chars)
            remaining = remaining[next_start:].lstrip()
        if remaining:
            passages.append(remaining)

    for paragraph in paragraphs:
        if len(paragraph) <= max_chars:
            passages.append(paragraph)
            continue
        sentences = re.split(r"(?<=[.!?।])\s+", paragraph)
        current = ""
        for sentence in sentences:
            if len(sentence) > max_chars:
                if current:
                    append_bounded(current)
                    current = ""
                append_bounded(sentence)
            elif current and len(current) + len(sentence) + 1 > max_chars:
                previous = current
                append_bounded(previous)
                carry = previous[-overlap_chars:] if overlap_chars else ""
                if carry and len(carry) + len(sentence) + 1 <= max_chars:
                    current = f"{carry} {sentence}"
                else:
                    current = sentence
            else:
                current = f"{current} {sentence}".strip()
        if current:
            append_bounded(current)
    return passages

def ensure_schema(db: sqlite3.Connection):
    db.executescript("""
    CREATE TABLE IF NOT EXISTS evidence_sources (
      id TEXT PRIMARY KEY, title TEXT NOT NULL, source_url TEXT NOT NULL DEFAULT '',
      publisher TEXT NOT NULL DEFAULT '', language TEXT NOT NULL DEFAULT 'unknown',
      source_type TEXT NOT NULL DEFAULT 'user_provided', licence TEXT NOT NULL DEFAULT 'unspecified',
      content_sha256 TEXT NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS evidence_passages (
      id TEXT PRIMARY KEY, source_id TEXT NOT NULL REFERENCES evidence_sources(id),
      passage_index INTEGER NOT NULL, text TEXT NOT NULL, token_count INTEGER NOT NULL,
      created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS claims (
      id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES model_runs(id),
      experiment_id TEXT NOT NULL, claim_text TEXT NOT NULL, language TEXT NOT NULL DEFAULT 'unknown',
      entities_json TEXT NOT NULL DEFAULT '[]', extraction_confidence REAL,
      response_start INTEGER, response_end INTEGER, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS claim_evidence (
      id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id),
      passage_id TEXT NOT NULL REFERENCES evidence_passages(id), rank INTEGER NOT NULL,
      score REAL NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS verifications (
      id TEXT PRIMARY KEY, claim_id TEXT NOT NULL REFERENCES claims(id),
      verdict TEXT NOT NULL, rationale TEXT NOT NULL, confidence REAL,
      evidence_ids_json TEXT NOT NULL, verifier_model TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'PENDING_HUMAN_REVIEW', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS human_reviews (
      id TEXT PRIMARY KEY, verification_id TEXT NOT NULL REFERENCES verifications(id),
      decision TEXT NOT NULL, reviewer_label TEXT NOT NULL DEFAULT 'reviewer',
      notes TEXT NOT NULL DEFAULT '', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS corrections (
      id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES model_runs(id),
      experiment_id TEXT NOT NULL, original_response TEXT NOT NULL,
      corrected_response TEXT NOT NULL, evidence_ids_json TEXT NOT NULL,
      status TEXT NOT NULL DEFAULT 'DRAFT', created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS retests (
      id TEXT PRIMARY KEY, correction_id TEXT NOT NULL REFERENCES corrections(id),
      response TEXT NOT NULL, verdict TEXT NOT NULL, rationale TEXT NOT NULL,
      model TEXT NOT NULL, created_at TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS failure_cards (
      id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL, run_id TEXT NOT NULL,
      claim_id TEXT NOT NULL, verification_id TEXT NOT NULL,
      review_id TEXT NOT NULL, correction_id TEXT,
      status TEXT NOT NULL, created_at TEXT NOT NULL
    );
    CREATE INDEX IF NOT EXISTS idx_passages_source ON evidence_passages(source_id);
    CREATE INDEX IF NOT EXISTS idx_claims_run ON claims(run_id);
    CREATE INDEX IF NOT EXISTS idx_verifications_claim ON verifications(claim_id);
    CREATE INDEX IF NOT EXISTS idx_failures_experiment ON failure_cards(experiment_id);
    """)


def add_evidence(db, title: str, text: str, source_url: str = "",
                 publisher: str = "", language: str = "unknown",
                 source_type: str = "user_provided", licence: str = "unspecified"):
    import hashlib
    clean = text.strip()
    if len(clean) < 30:
        raise ValueError("Evidence text must contain at least 30 characters.")
    digest = hashlib.sha256(clean.encode("utf-8")).hexdigest()
    existing = db.execute("SELECT id FROM evidence_sources WHERE content_sha256 = ?", (digest,)).fetchone()
    if existing:
        return existing["id"], 0, True
    source_id = f"SRC-{uuid4().hex[:10].upper()}"
    db.execute("""INSERT INTO evidence_sources
        (id,title,source_url,publisher,language,source_type,licence,content_sha256,created_at)
        VALUES (?,?,?,?,?,?,?,?,?)""",
        (source_id,title.strip(),source_url.strip(),publisher.strip(),language.strip(),
         source_type,licence,digest,now()))
    passages = split_passages(clean)
    for index, passage in enumerate(passages):
        passage_id = f"EV-{uuid4().hex[:10].upper()}"
        db.execute("""INSERT INTO evidence_passages
            (id,source_id,passage_index,text,token_count,created_at) VALUES (?,?,?,?,?,?)""",
            (passage_id,source_id,index,passage,len(tokenise(passage)),now()))
    return source_id, len(passages), False


def claim_is_duplicate(candidate: str, existing: list[str], threshold: float = 0.88) -> bool:
    """Detect exact and near-identical claim repeats without merging polarity changes."""
    def terms(value):
        stop_words = {"a", "an", "the", "and", "or", "of", "to", "in", "on", "for", "with", "by", "from", "as", "at"}
        return set(tokenise(value)) - stop_words

    candidate_terms = terms(candidate)
    if not candidate_terms:
        return True
    negation_terms = {"no", "not", "never", "neither", "without", "cannot", "can't", "doesn't", "isn't", "aren't", "wasn't", "weren't", "n't"}
    candidate_negated = bool(candidate_terms & negation_terms)
    for prior in existing:
        prior_terms = terms(prior)
        if not prior_terms:
            continue
        if bool(prior_terms & negation_terms) != candidate_negated:
            continue
        if candidate_terms == prior_terms:
            return True
        overlap = len(candidate_terms & prior_terms) / max(len(candidate_terms | prior_terms), 1)
        if overlap >= threshold:
            return True
    return False


def character_ngrams(value: str, n: int = 3) -> set[str]:
    grams = set()
    for token in tokenise(value):
        if len(token) < n:
            grams.add(token)
        else:
            for index in range(len(token) - n + 1):
                grams.add(token[index:index + n])
    return grams


def retrieve_bm25(db, query: str, limit: int = 5, language: str | None = None):
    query_terms = tokenise(query)
    if not query_terms:
        return []
    query_grams = character_ngrams(query)
    rows = db.execute("""SELECT p.id AS passage_id,p.text,p.token_count,
        s.id AS source_id,s.title,s.source_url,s.publisher,s.language,s.source_type
        FROM evidence_passages p JOIN evidence_sources s ON s.id=p.source_id""").fetchall()
    if not rows:
        return []
    docs = []
    document_frequency = Counter()
    gram_document_frequency = Counter()
    for row in rows:
        terms = tokenise(row["text"])
        frequencies = Counter(terms)
        grams = character_ngrams(row["text"])
        docs.append((row, frequencies, len(terms), grams))
        for term in set(terms):
            document_frequency[term] += 1
        for gram in grams:
            gram_document_frequency[gram] += 1
    average_length = sum(item[2] for item in docs) / len(docs)
    scored = []
    for row, frequencies, length, grams in docs:
        lexical_score = 0.0
        for term in query_terms:
            if not frequencies[term]:
                continue
            idf = math.log(1 + (len(docs) - document_frequency[term] + 0.5) /
                           (document_frequency[term] + 0.5))
            denominator = frequencies[term] + 1.2 * (1 - 0.75 + 0.75 * length / max(average_length, 1))
            lexical_score += idf * frequencies[term] * 2.2 / denominator
        fuzzy_score = 0.0
        if query_grams:
            matched_weight = 0.0
            total_weight = 0.0
            for gram in query_grams:
                weight = math.log(1 + (len(docs) - gram_document_frequency[gram] + 0.5) /
                                  (gram_document_frequency[gram] + 0.5))
                total_weight += weight
                if gram in grams:
                    matched_weight += weight
            if total_weight:
                fuzzy_score = matched_weight / total_weight
        # Prefer meaningful lexical overlap. For a short misspelled query,
        # permit a strong IDF-weighted character match as a fallback; weak
        # fuzzy matches alone remain excluded.
        meaningful_overlap = _has_meaningful_overlap(query, row["text"])
        if not ((lexical_score > 0 and meaningful_overlap) or fuzzy_score >= 0.42):
            continue
        base_score = lexical_score + (0.35 * fuzzy_score)
        language_match = bool(language and language.casefold() != "unknown" and
                              row["language"].casefold() == language.casefold())
        score = base_score * (1.15 if language_match else 1.0)
        if score > 0:
            item = dict(row)
            item["score"] = round(score, 6)
            item["lexical_score"] = round(lexical_score, 6)
            item["character_score"] = round(fuzzy_score, 6)
            item["language_match"] = language_match
            scored.append(item)
    scored.sort(key=lambda item: item["score"], reverse=True)
    return scored[:limit]

def list_evidence(db):
    rows = db.execute("""SELECT s.*,COUNT(p.id) AS passage_count
        FROM evidence_sources s LEFT JOIN evidence_passages p ON p.source_id=s.id
        GROUP BY s.id ORDER BY s.created_at DESC""").fetchall()
    return [dict(row) for row in rows]
