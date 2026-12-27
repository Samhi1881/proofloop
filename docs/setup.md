# Local setup

## Frontend

Requires Node.js 20.9 or newer.

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

## Backend

Requires Python 3.11 or newer.

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Health check: http://localhost:8000/health
API docs: http://localhost:8000/docs

## Provider credentials

Copy `backend/.env.example` to `backend/.env` and configure `OPENAI_API_KEY`, `OPENAI_MODEL`, and optionally `OPENAI_BASE_URL`. The backend exposes an OpenAI-compatible chat-completions adapter. Keep secrets on the backend and never commit `.env` files. The UI can generate five adversarial questions, approve/reject them, and run approved questions against the configured target model. Provider calls require a valid key and model identifier; missing configuration is reported rather than simulated.
