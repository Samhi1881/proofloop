import hashlib
import json
import os
import re
import sqlite3
import time
from contextlib import contextmanager
from urllib.parse import urlsplit
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator, model_validator
from . import reliability, access_control
from .language_registry import get_registry

# Load the repository-root .env first so the existing SARVAM_API_KEY works.
# backend/.env supplies any additional settings; process variables take precedence.
BACKEND_ENV = Path(__file__).resolve().parents[1] / ".env"
ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ROOT_ENV)
load_dotenv(BACKEND_ENV)

DATABASE_PATH = Path(os.getenv("PROOFLOOP_DATABASE_PATH", "proofloop.db"))
SARVAM_KEY = os.getenv("SARVAM_API_KEY", "")
API_KEY = SARVAM_KEY or os.getenv("OPENAI_API_KEY", "")
IS_SARVAM = bool(SARVAM_KEY) or os.getenv("OPENAI_BASE_URL", "").startswith("https://api.sarvam.ai")
BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.sarvam.ai/v2" if IS_SARVAM else "https://api.openai.com/v1").rstrip("/")
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "sarvam-105b" if IS_SARVAM else "")
API_MODE = os.getenv("OPENAI_API_MODE", "chat_completions" if IS_SARVAM else "responses").strip().lower()

class RequestBodyLimitMiddleware:
    """Bound request buffering before JSON parsing; protects every API route."""

    def __init__(self, app, max_bytes: int = 1_048_576):
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        content_length = next(
            (value for key, value in scope.get("headers", []) if key.lower() == b"content-length"),
            None,
        )
        if content_length is not None:
            try:
                if int(content_length) > self.max_bytes:
                    await self._reject(send)
                    return
            except ValueError:
                pass

        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            body.extend(message.get("body", b""))
            if len(body) > self.max_bytes:
                await self._reject(send)
                return
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay_body():
            nonlocal replayed
            if replayed:
                return {"type": "http.disconnect"}
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay_body, send)

    async def _reject(self, send):
        payload = b'{"detail":"Request body exceeds the 1 MiB limit."}'
        await send({"type": "http.response.start", "status": 413, "headers": [
            (b"content-type", b"application/json"),
            (b"content-length", str(len(payload)).encode("ascii")),
            (b"cache-control", b"no-store"),
        ]})
        await send({"type": "http.response.body", "body": payload})


app = FastAPI(title="ProofLoop API", version="0.2.0", description="Evidence-grounded multilingual GenAI reliability experiments")
app.add_middleware(RequestBodyLimitMiddleware, max_bytes=1_048_576)


def configured_cors_origins(value: str | None = None) -> list[str]:
    raw = value if value is not None else os.getenv(
        "PROOFLOOP_CORS_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    )
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    if not origins:
        raise RuntimeError("PROOFLOOP_CORS_ORIGINS must contain at least one explicit origin.")
    if "*" in origins:
        raise RuntimeError("Wildcard CORS origins are not allowed while credentials are enabled.")

    normalized = []
    for origin in origins:
        try:
            parsed = urlsplit(origin)
            valid_port = parsed.port is None or 1 <= parsed.port <= 65535
        except ValueError:
            valid_port = False
            parsed = None
        if (
            parsed is None
            or parsed.scheme.lower() not in {"http", "https"}
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.path not in {"", "/"}
            or parsed.query
            or parsed.fragment
            or not valid_port
        ):
            raise RuntimeError("Each CORS origin must be an explicit HTTP or HTTPS origin without a path, query, fragment or credentials.")
        normalized_origin = f"{parsed.scheme.lower()}://{parsed.netloc}".rstrip("/")
        normalized.append(normalized_origin)
    return list(dict.fromkeys(normalized))


app.add_middleware(
    CORSMiddleware,
    allow_origins=configured_cors_origins(),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(), geolocation=()")
    return response


class ExperimentCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    language_profile: str = Field(default="English", max_length=120)
    target_provider: str = Field(default="auto", max_length=80)
    target_model: str = Field(default="", max_length=160)
    question_count: int = Field(default=5, ge=5, le=100)
    repetitions: int = Field(default=3, ge=1, le=10)

    @model_validator(mode="after")
    def bound_provider_calls(self):
        if self.question_count * self.repetitions > 100:
            raise ValueError("An experiment is limited to 100 target-model calls; reduce question_count or repetitions.")
        return self


class QuestionUpdate(BaseModel):
    question_text: str = Field(min_length=8, max_length=2000)
    approved: bool


class RunRequest(BaseModel):
    model: str | None = Field(default=None, max_length=160)

class MatrixCreate(BaseModel):
    question_id: str = Field(min_length=3, max_length=40)
    language_codes: list[str] = Field(min_length=1, max_length=23)
    formats: list[str] = Field(min_length=1, max_length=3)


class VariantReview(BaseModel):
    decision: str = Field(pattern="^(APPROVED|REJECTED|UNCLEAR|WRONG_TRANSLATION)$")
    reviewer_id: str = Field(min_length=2, max_length=120)
    reviewer_notes: str = Field(min_length=12, max_length=2000)
    corrected_text: str | None = Field(default=None, max_length=4000)

    @field_validator("reviewer_id")
    @classmethod
    def validate_reviewer_id(cls, value):
        cleaned = value.strip()
        if cleaned.casefold() in {"reviewer", "language-reviewer", "anonymous", "student-review"}:
            raise ValueError("Use a distinct reviewer label or handle.")
        return cleaned

    @field_validator("reviewer_notes")
    @classmethod
    def validate_reviewer_notes(cls, value):
        cleaned = value.strip()
        if len(cleaned) < 12:
            raise ValueError("Provide a meaningful language-review rationale of at least 12 characters.")
        return cleaned

    @field_validator("corrected_text")
    @classmethod
    def validate_corrected_text(cls, value):
        if value is not None:
            value = value.strip()
            if not value:
                raise ValueError("Corrected text cannot be blank.")
        return value

    @model_validator(mode="after")
    def require_correction_for_wrong_translation(self):
        if self.decision == "WRONG_TRANSLATION" and not self.corrected_text:
            raise ValueError("Corrected text is required when the decision is WRONG_TRANSLATION.")
        return self


@contextmanager
def connection():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATABASE_PATH, timeout=5.0)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.execute("PRAGMA busy_timeout = 5000")
    try:
        yield db
        db.commit()
    finally:
        db.close()


def initialize_database():
    with connection() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS experiments (
            id TEXT PRIMARY KEY, name TEXT NOT NULL, language_profile TEXT NOT NULL,
            target_provider TEXT NOT NULL, target_model TEXT NOT NULL,
            question_count INTEGER NOT NULL, repetitions INTEGER NOT NULL,
            status TEXT NOT NULL, created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS questions (
            id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL REFERENCES experiments(id),
            question_text TEXT NOT NULL, language_profile TEXT NOT NULL,
            challenge_type TEXT NOT NULL, difficulty TEXT NOT NULL,
            expected_answer TEXT NOT NULL, status TEXT NOT NULL, created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS model_runs (
            id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL REFERENCES experiments(id),
            question_id TEXT NOT NULL REFERENCES questions(id), repetition INTEGER NOT NULL,
            provider TEXT NOT NULL, model TEXT NOT NULL, prompt TEXT NOT NULL,
            response TEXT NOT NULL, latency_ms INTEGER, prompt_tokens INTEGER,
            completion_tokens INTEGER, status TEXT NOT NULL, error_code TEXT,
            created_at TEXT NOT NULL
        )""")

        db.execute("""CREATE TABLE IF NOT EXISTS experiment_provenance (
            experiment_id TEXT PRIMARY KEY REFERENCES experiments(id),
            schema_version INTEGER NOT NULL, provider TEXT NOT NULL, model TEXT NOT NULL,
            api_mode TEXT NOT NULL, endpoint_host TEXT, verifier_provider TEXT,
            verifier_model TEXT, verifier_configured INTEGER NOT NULL,
            retrieval_method TEXT NOT NULL, prompt_version TEXT NOT NULL,
            software_commit TEXT, created_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS run_provenance (
            run_id TEXT PRIMARY KEY REFERENCES model_runs(id),
            prompt_sha256 TEXT NOT NULL, temperature REAL NOT NULL,
            provider TEXT NOT NULL, model TEXT NOT NULL, api_mode TEXT NOT NULL,
            endpoint_host TEXT, verifier_provider TEXT, verifier_model TEXT,
            retrieval_method TEXT NOT NULL, software_commit TEXT,
            recorded_at TEXT NOT NULL
        )""")
        db.execute("""CREATE TABLE IF NOT EXISTS verification_attempts (
            id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES model_runs(id),
            status TEXT NOT NULL, verifier_provider TEXT, verifier_model TEXT,
            independent INTEGER NOT NULL, error_code TEXT, error_message TEXT,
            claim_count INTEGER, started_at TEXT NOT NULL, finished_at TEXT
        )""")

        db.execute("""CREATE TABLE IF NOT EXISTS question_variants (
            id TEXT PRIMARY KEY, experiment_id TEXT NOT NULL REFERENCES experiments(id),
            source_question_id TEXT NOT NULL REFERENCES questions(id),
            language_name TEXT NOT NULL, language_code TEXT NOT NULL,
            writing_format TEXT NOT NULL, question_text TEXT NOT NULL,
            semantic_equivalence_status TEXT NOT NULL, reviewer_decision TEXT,
            reviewer_id TEXT, reviewer_notes TEXT, corrected_text TEXT,
            created_at TEXT NOT NULL, reviewed_at TEXT
        )""")
        reliability.ensure_schema(db)
        access_control.ensure_schema(db)


def serialize(row: sqlite3.Row) -> dict:
    return dict(row)


def provider_name() -> str:
    """Return the configured provider family for persisted run metadata."""
    return "sarvam" if IS_SARVAM else "openai-compatible"


def require_provider(model: str | None = None):
    if not API_KEY:
        raise HTTPException(status_code=503, detail="Provider is not configured. Set SARVAM_API_KEY or OPENAI_API_KEY in the root or backend .env file.")
    selected_model = model or DEFAULT_MODEL
    if not selected_model:
        raise HTTPException(status_code=503, detail="Set OPENAI_MODEL or provide a model identifier.")
    return selected_model


async def chat_completion(messages: list[dict], model: str, temperature: float = 0.2, *, api_key: str | None = None, base_url: str | None = None, api_mode: str | None = None):
    selected_key = api_key or API_KEY
    selected_base = (base_url or BASE_URL).rstrip("/")
    selected_mode = (api_mode or API_MODE).strip().lower()
    if not selected_key:
        raise HTTPException(status_code=503, detail="The selected model provider is not configured.")
    headers = {"Authorization": f"Bearer {selected_key}", "Content-Type": "application/json"}
    if selected_mode == "responses":
        payload = {"model": model, "input": messages, "store": False}
        endpoint = f"{selected_base}/responses"
    elif selected_mode == "chat_completions":
        payload = {"model": model, "messages": messages, "temperature": temperature}
        endpoint = f"{selected_base}/chat/completions"
    else:
        raise HTTPException(status_code=500, detail="API mode must be chat_completions or responses.")
    try:
        async with httpx.AsyncClient(timeout=httpx.Timeout(90.0, connect=15.0)) as client:
            response = await client.post(endpoint, headers=headers, json=payload)
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Model provider timed out. No successful response was recorded.")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Could not reach the configured model provider.")
    if response.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Model provider returned HTTP {response.status_code}. Check provider configuration and model access.")
    try:
        data = response.json()
    except ValueError:
        raise HTTPException(status_code=502, detail="Model provider returned a non-JSON response.")
    if selected_mode == "responses":
        generated = data.get("output_text")
        if not isinstance(generated, str) or not generated.strip():
            fragments = []
            for item in data.get("output", []):
                for part in item.get("content", []):
                    if part.get("type") == "output_text" and isinstance(part.get("text"), str):
                        fragments.append(part["text"])
            generated = "\n".join(fragments)
        usage = data.get("usage") or {}
        normalized_usage = {"prompt_tokens": usage.get("input_tokens"), "completion_tokens": usage.get("output_tokens")}
    else:
        choices = data.get("choices") or []
        if not choices:
            raise HTTPException(status_code=502, detail="Model provider returned no completion choices.")
        message = choices[0].get("message") or {}
        generated = message.get("content")
        normalized_usage = data.get("usage") or {}
    if not isinstance(generated, str) or not generated.strip():
        raise HTTPException(status_code=502, detail="Model provider returned an empty or non-text response.")
    return generated, normalized_usage


@app.on_event("startup")
def startup():
    initialize_database()


@app.get("/api/v1/languages")
def language_registry():
    return get_registry()


@app.get("/health")
def health():
    return {"status": "ok", "service": "proofloop-api", "version": "0.2.0"}


@app.get("/api/v1/providers/status")
def provider_status():
    return {"provider": "sarvam" if IS_SARVAM else "openai-compatible", "api_mode": API_MODE, "configured": bool(API_KEY and DEFAULT_MODEL), "model_configured": bool(DEFAULT_MODEL), "model": DEFAULT_MODEL or None, "independent_verifier_configured": bool(os.getenv("PROOFLOOP_VERIFIER_API_KEY") and os.getenv("PROOFLOOP_VERIFIER_MODEL") and os.getenv("PROOFLOOP_VERIFIER_BASE_URL")), "verifier_model": os.getenv("PROOFLOOP_VERIFIER_MODEL") or None}


@app.get("/api/v1/experiments")
def list_experiments():
    with connection() as db:
        rows = db.execute("""SELECT e.*, (SELECT COUNT(*) FROM model_runs r WHERE r.experiment_id = e.id) AS run_count FROM experiments e ORDER BY e.created_at DESC""").fetchall()
    return {"items": [serialize(row) for row in rows], "count": len(rows)}


@app.post("/api/v1/experiments", status_code=201)
def create_experiment(payload: ExperimentCreate):
    experiment_id = f"EXP-{uuid4().hex[:8].upper()}"
    created_at = datetime.now(timezone.utc).isoformat()
    selected_provider = provider_name() if payload.target_provider == "auto" else payload.target_provider
    selected_model = payload.target_model or DEFAULT_MODEL
    verifier_configured = bool(os.getenv("PROOFLOOP_VERIFIER_API_KEY") and os.getenv("PROOFLOOP_VERIFIER_MODEL") and os.getenv("PROOFLOOP_VERIFIER_BASE_URL"))
    with connection() as db:
        db.execute("""INSERT INTO experiments
            (id, name, language_profile, target_provider, target_model, question_count, repetitions, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (experiment_id, payload.name, payload.language_profile, selected_provider,
             selected_model, payload.question_count, payload.repetitions, "CONFIGURED", created_at))
        db.execute("""INSERT INTO experiment_provenance
            (experiment_id,schema_version,provider,model,api_mode,endpoint_host,verifier_provider,
             verifier_model,verifier_configured,retrieval_method,prompt_version,software_commit,created_at)
            VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (experiment_id,1,selected_provider,selected_model,API_MODE,urlsplit(BASE_URL).hostname,
             os.getenv("PROOFLOOP_VERIFIER_PROVIDER","openrouter") if verifier_configured else None,
             os.getenv("PROOFLOOP_VERIFIER_MODEL") or None,int(verifier_configured),
             os.getenv("PROOFLOOP_RETRIEVAL_METHOD","bm25"),
             os.getenv("PROOFLOOP_PROMPT_VERSION","unspecified"),
             os.getenv("PROOFLOOP_GIT_COMMIT") or None,created_at))
    return {"id": experiment_id, **payload.model_dump(), "target_provider": selected_provider, "target_model": selected_model, "status": "CONFIGURED", "created_at": created_at, "run_count": 0, "questions": [], "runs": []}


@app.get("/api/v1/experiments/{experiment_id}")
def get_experiment(experiment_id: str):
    with connection() as db:
        row = db.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    return serialize(row)



@app.post("/api/v1/experiments/{experiment_id}/matrix", status_code=201)
async def create_language_matrix(experiment_id: str, payload: MatrixCreate):
    registry = get_registry()
    languages = {item["code"]: item for item in registry["items"]}
    if len(set(payload.language_codes)) != len(payload.language_codes) or len(set(payload.formats)) != len(payload.formats):
        raise HTTPException(status_code=422, detail="Language codes and formats must be unique.")
    unknown = [code for code in payload.language_codes if code not in languages]
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown language codes: {', '.join(unknown)}")
    allowed_formats = {item["id"] for item in registry["formats"]}
    invalid = [value for value in payload.formats if value not in allowed_formats]
    if invalid:
        raise HTTPException(status_code=422, detail=f"Unsupported formats: {', '.join(invalid)}")
    if len(payload.language_codes) * len(payload.formats) > 30:
        raise HTTPException(status_code=422, detail="A matrix is limited to 30 variants per request.")
    with connection() as db:
        experiment = db.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
        source = db.execute("SELECT * FROM questions WHERE id = ? AND experiment_id = ?", (payload.question_id, experiment_id)).fetchone()
    if experiment is None or source is None:
        raise HTTPException(status_code=404, detail="Experiment or source question not found.")
    if source["status"] != "APPROVED":
        raise HTTPException(status_code=409, detail="Approve the source question before generating variants.")
    model = require_provider(experiment["target_model"] or None)
    targets = [{"language_code": code, "language": languages[code]["name"], "format": fmt}
               for code in payload.language_codes for fmt in payload.formats]
    prompt = (
        "Create semantically equivalent question variants for a multilingual AI reliability experiment. "
        "Preserve entities, dates, quantities, negation, uncertainty, presuppositions and difficulty. "
        "Do not answer the question or add facts. Romanized means natural Latin-script rendering; "
        "code_mixed means natural English plus the requested language. Return JSON only with a variants array; "
        "each item must contain language_code, format, question_text and equivalence_notes. "
        f"Source language profile: {source['language_profile']}. Source question: {source['question_text']}. "
        f"Requested variants: {json.dumps(targets, ensure_ascii=False)}"
    )
    generated, _ = await chat_completion([
        {"role": "system", "content": "You are a careful multilingual question adapter. Return valid JSON only."},
        {"role": "user", "content": prompt}
    ], model, 0.2)
    cleaned = re.sub(r"^\s*```(?:json)?|```\s*$", "", generated.strip(), flags=re.IGNORECASE)
    try:
        items = json.loads(cleaned).get("variants", [])
    except (json.JSONDecodeError, AttributeError):
        raise HTTPException(status_code=502, detail="Variant generator returned invalid JSON.")
    if not isinstance(items, list) or len(items) != len(targets):
        raise HTTPException(status_code=502, detail="Variant generator did not return the requested number of variants.")
    keyed = {(item.get("language_code"), item.get("format")): item for item in items if isinstance(item, dict)}
    created = []
    with connection() as db:
        for target in targets:
            item = keyed.get((target["language_code"], target["format"]))
            if not item or not isinstance(item.get("question_text"), str) or len(item["question_text"].strip()) < 5:
                raise HTTPException(status_code=502, detail="A generated variant was missing or invalid.")
            record = {
                "id": f"VAR-{uuid4().hex[:10].upper()}", "experiment_id": experiment_id,
                "source_question_id": source["id"], "language_name": target["language"],
                "language_code": target["language_code"], "writing_format": target["format"],
                "question_text": item["question_text"].strip(), "semantic_equivalence_status": "PENDING_HUMAN_REVIEW",
                "reviewer_decision": None, "reviewer_id": None, "reviewer_notes": None,
                "corrected_text": None, "created_at": datetime.now(timezone.utc).isoformat(), "reviewed_at": None
            }
            db.execute("""INSERT INTO question_variants
                (id, experiment_id, source_question_id, language_name, language_code, writing_format,
                 question_text, semantic_equivalence_status, reviewer_decision, reviewer_id,
                 reviewer_notes, corrected_text, created_at, reviewed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", tuple(record.values()))
            created.append(record)
    return {"items": created, "count": len(created), "source_question_id": source["id"],
            "provider": "openai-compatible", "model": model,
            "notice": "Generated variants are drafts. Fluent-speaker approval is required before comparative evaluation."}


@app.get("/api/v1/experiments/{experiment_id}/matrix")
def list_language_matrix(experiment_id: str):
    with connection() as db:
        exists = db.execute("SELECT id FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Experiment not found.")
        rows = db.execute("SELECT * FROM question_variants WHERE experiment_id = ? ORDER BY created_at", (experiment_id,)).fetchall()
    return {"items": [serialize(row) for row in rows], "count": len(rows)}


@app.patch("/api/v1/experiments/{experiment_id}/matrix/{variant_id}/review")
def review_language_variant(experiment_id: str, variant_id: str, payload: VariantReview):
    decisions = {"APPROVED", "REJECTED", "UNCLEAR", "WRONG_TRANSLATION"}
    if payload.decision not in decisions:
        raise HTTPException(status_code=422, detail=f"Decision must be one of: {', '.join(sorted(decisions))}.")
    if payload.decision == "WRONG_TRANSLATION" and not payload.corrected_text:
        raise HTTPException(status_code=422, detail="Provide corrected_text when marking a translation as wrong.")
    now = datetime.now(timezone.utc).isoformat()
    with connection() as db:
        cursor = db.execute("""UPDATE question_variants SET semantic_equivalence_status = ?,
            reviewer_decision = ?, reviewer_id = ?, reviewer_notes = ?, corrected_text = ?, reviewed_at = ?
            WHERE id = ? AND experiment_id = ?""",
            (payload.decision, payload.decision, payload.reviewer_id, payload.reviewer_notes,
             payload.corrected_text, now, variant_id, experiment_id))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Language variant not found.")
        row = db.execute("SELECT * FROM question_variants WHERE id = ?", (variant_id,)).fetchone()
    return serialize(row)


@app.get("/api/v1/experiments/{experiment_id}/questions")
def list_questions(experiment_id: str):
    with connection() as db:
        exists = db.execute("SELECT id FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Experiment not found")
        rows = db.execute("SELECT * FROM questions WHERE experiment_id = ? ORDER BY created_at", (experiment_id,)).fetchall()
    return {"items": [serialize(row) for row in rows], "count": len(rows)}


@app.post("/api/v1/experiments/{experiment_id}/questions/generate", status_code=201)
async def generate_questions(experiment_id: str):
    with connection() as db:
        experiment = db.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    model = require_provider()
    count = experiment["question_count"]
    language = experiment["language_profile"]
    prompt = (
        f"Generate exactly {count} realistic adversarial factual questions for a GenAI reliability evaluation. "
        f"Input profile: {language}. Do not assume a specific Indian language if the profile is broad. "
        "Include a varied mix of false-premise, numerical/temporal, ambiguity, multi-hop and insufficient-evidence traps. "
        "For code-mixed profiles, write natural code-mixed language and preserve the requested language mixture. "
        "Return only a JSON object with key questions; each item must have question_text, challenge_type, difficulty, expected_answer. "
        "Do not invent a factual answer when evidence would be insufficient; state the expected evidence requirement."
    )
    text, _ = await chat_completion([{"role": "system", "content": "You generate linguistically natural adversarial evaluation questions. Output valid JSON only."}, {"role": "user", "content": prompt}], model, 0.7)
    cleaned = re.sub(r"^\s*```(?:json)?|\`\`\`\s*$", "", text.strip(), flags=re.IGNORECASE)
    try:
        parsed = json.loads(cleaned)
        items = parsed.get("questions", [])
    except (json.JSONDecodeError, AttributeError):
        raise HTTPException(status_code=502, detail="Question generator response was not valid JSON. Regenerate after checking provider compatibility.")
    if not isinstance(items, list) or len(items) != count:
        raise HTTPException(status_code=502, detail=f"Question generator must return exactly {count} questions.")
    created = []
    with connection() as db:
        for item in items:
            if not isinstance(item, dict) or not isinstance(item.get("question_text"), str) or len(item["question_text"].strip()) < 8:
                raise HTTPException(status_code=502, detail="Question generator returned an invalid question item.")
            question_id = f"Q-{uuid4().hex[:10].upper()}"
            record = {
                "id": question_id, "experiment_id": experiment_id,
                "question_text": item["question_text"].strip(), "language_profile": language,
                "challenge_type": str(item.get("challenge_type", "unspecified"))[:100],
                "difficulty": str(item.get("difficulty", "unspecified"))[:40],
                "expected_answer": str(item.get("expected_answer", ""))[:2000],
                "status": "PENDING_REVIEW", "created_at": datetime.now(timezone.utc).isoformat(),
            }
            db.execute("""INSERT INTO questions
                (id, experiment_id, question_text, language_profile, challenge_type, difficulty, expected_answer, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                tuple(record.values()))
            created.append(record)
    return {"items": created, "count": len(created), "provider": provider_name(), "model": model}


@app.patch("/api/v1/experiments/{experiment_id}/questions/{question_id}")
def update_question(experiment_id: str, question_id: str, payload: QuestionUpdate):
    status = "APPROVED" if payload.approved else "REJECTED"
    with connection() as db:
        cursor = db.execute(
            "UPDATE questions SET question_text = ?, status = ? WHERE id = ? AND experiment_id = ?",
            (payload.question_text.strip(), status, question_id, experiment_id),
        )
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Question not found")
        row = db.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    return serialize(row)


@app.post("/api/v1/experiments/{experiment_id}/run")
async def run_experiment(experiment_id: str, payload: RunRequest):
    with connection() as db:
        experiment = db.execute("SELECT * FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
        questions = db.execute("SELECT * FROM questions WHERE experiment_id = ? AND status = 'APPROVED' ORDER BY created_at", (experiment_id,)).fetchall()
    if experiment is None:
        raise HTTPException(status_code=404, detail="Experiment not found")
    if not questions:
        raise HTTPException(status_code=409, detail="Approve at least one generated question before running the target model.")
    model = require_provider(payload.model or experiment["target_model"] or None)
    runs = []
    for question in questions:
        for repetition in range(1, experiment["repetitions"] + 1):
            prompt = question["question_text"]
            started = time.perf_counter()
            try:
                answer, usage = await chat_completion([{"role": "user", "content": prompt}], model, 0.0)
                latency = int((time.perf_counter() - started) * 1000)
                status, error_code = "SUCCEEDED", None
            except HTTPException as exc:
                answer, usage = "", {}
                latency = int((time.perf_counter() - started) * 1000)
                status, error_code = "FAILED", str(exc.status_code)
            run_id = f"RUN-{uuid4().hex[:10].upper()}"
            record = {
                "id": run_id, "experiment_id": experiment_id, "question_id": question["id"],
                "repetition": repetition, "provider": provider_name(), "model": model,
                "prompt": prompt, "response": answer, "latency_ms": latency,
                "prompt_tokens": usage.get("prompt_tokens"), "completion_tokens": usage.get("completion_tokens"),
                "status": status, "error_code": error_code, "created_at": datetime.now(timezone.utc).isoformat(),
            }
            prompt_hash = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
            with connection() as db:
                db.execute("""INSERT INTO model_runs
                    (id, experiment_id, question_id, repetition, provider, model, prompt, response,
                     latency_ms, prompt_tokens, completion_tokens, status, error_code, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", tuple(record.values()))
                db.execute("""INSERT INTO run_provenance
                    (run_id,prompt_sha256,temperature,provider,model,api_mode,endpoint_host,
                     verifier_provider,verifier_model,retrieval_method,software_commit,recorded_at)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                    (run_id,prompt_hash,0.0,provider_name(),model,API_MODE,urlsplit(BASE_URL).hostname,
                     os.getenv("PROOFLOOP_VERIFIER_PROVIDER","openrouter") if os.getenv("PROOFLOOP_VERIFIER_MODEL") else None,
                     os.getenv("PROOFLOOP_VERIFIER_MODEL") or None,
                     os.getenv("PROOFLOOP_RETRIEVAL_METHOD","bm25"),
                     os.getenv("PROOFLOOP_GIT_COMMIT") or None,record["created_at"]))
            runs.append(record)
    with connection() as db:
        db.execute("UPDATE experiments SET status = 'MODEL_RUNS_COMPLETE' WHERE id = ?", (experiment_id,))
    return {"items": runs, "count": len(runs), "succeeded": sum(1 for run in runs if run["status"] == "SUCCEEDED"), "failed": sum(1 for run in runs if run["status"] == "FAILED")}


@app.get("/api/v1/experiments/{experiment_id}/runs")
def list_runs(experiment_id: str):
    with connection() as db:
        exists = db.execute("SELECT id FROM experiments WHERE id = ?", (experiment_id,)).fetchone()
        if exists is None:
            raise HTTPException(status_code=404, detail="Experiment not found")
        rows = db.execute("SELECT * FROM model_runs WHERE experiment_id = ? ORDER BY created_at", (experiment_id,)).fetchall()
    return {"items": [serialize(row) for row in rows], "count": len(rows)}


from .pipeline_api import router as reliability_router
app.include_router(reliability_router)
