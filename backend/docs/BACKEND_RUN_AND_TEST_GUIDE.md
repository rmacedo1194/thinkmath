# Backend Run and Test Guide

This guide is for working on the backend only, without connecting a frontend.

## Goal

Be able to:

1. Install the backend environment with `uv`.
2. Start PostgreSQL locally with Docker Compose.
3. Run Alembic migrations.
4. Start the FastAPI server.
5. Test the API manually using Swagger UI or `curl`.
6. Run the automated tests that exist today.

## Prerequisites

- Python 3.12+ recommended
- `uv` installed
- Docker installed

Check tools:

```bash
uv --version
python3 --version
docker --version
docker compose version
```

## 1. Create the virtual environment

From the repo root:

```bash
cd /Users/rogermacedomilla/Documents/mvp
uv venv .venv
```

Activate it:

```bash
source .venv/bin/activate
```

## 2. Install backend dependencies with uv

This repo currently uses `requirements.txt`, not `pyproject.toml`, so use `uv pip`:

```bash
cd backend
uv pip install -r requirements.txt
```

## 3. Configure environment variables

```bash
cp .env.example .env
```

Current local defaults in this workspace:

- `LLM_PROVIDER=ollama`
- `LLM_MODEL=gemma4:e4b`
- `OLLAMA_BASE_URL=http://127.0.0.1:11434`
- `DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5433/student_research_chatbot`

That means this backend is currently set up to use your local Ollama model instead of OpenAI.

## 4. Start PostgreSQL

From `backend/`:

```bash
docker compose up -d db
```

Check that the database is healthy:

```bash
docker compose ps
```

## 5. Run migrations

Still from `backend/` with the virtualenv active:

```bash
alembic upgrade head
```

If you want to inspect migration history:

```bash
alembic history
```

## 6. Run the API locally

From `backend/`:

```bash
uv run uvicorn app.main:app --reload
```

Expected local URLs:

- API root: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- Health endpoint: `http://127.0.0.1:8000/health`

If you are using the local model, make sure Ollama is serving before testing the chat/proposal endpoints:

```bash
ollama list
```

The expected model in this workspace is:

```bash
gemma4:e4b
```

## 7. Manual backend-only test flow

You can test everything without a frontend through Swagger UI or `curl`.

### Step A: create a student

```bash
curl -X POST http://127.0.0.1:8000/api/v1/students \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Roger",
    "grade": "10th grade",
    "section": "A"
  }'
```

Save the returned `id` as `STUDENT_ID`.

### Step B: submit a survey

```bash
curl -X POST http://127.0.0.1:8000/api/v1/surveys \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "46034d38-5db9-4dab-ba5e-943eae452451",
    "favorite_subjects": ["Biology", "Technology"],
    "interests": ["AI", "health", "education"],
    "skills": ["teamwork", "communication"],
    "preferred_project_type": "research",
    "preferred_methodology": "survey",
    "available_time": "2 weeks",
    "difficulty_preference": "medium",
    "additional_notes": "I prefer something practical"
  }'
```

### Step C: start a conversation

```bash
curl -X POST http://127.0.0.1:8000/api/v1/conversations/start \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "46034d38-5db9-4dab-ba5e-943eae452451"
  }'
```

Save the returned `id` as `CONVERSATION_ID`.

### Step D: get initial topic suggestions

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat/suggestions \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "46034d38-5db9-4dab-ba5e-943eae452451"
  }'
```

### Step E: continue the chat

```bash
curl -X POST http://127.0.0.1:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "STUDENT_ID",
    "conversation_id": "CONVERSATION_ID",
    "message": "I like the second topic"
  }'
```

### Step F: finalize the proposal

```bash
curl -X POST http://127.0.0.1:8000/api/v1/proposals/finalize \
  -H "Content-Type: application/json" \
  -d '{
    "student_id": "STUDENT_ID",
    "conversation_id": "CONVERSATION_ID"
  }'
```

## 8. Automated tests

Run the tests that exist today:

```bash
uv run pytest
```

Current reality:

- `tests/test_health.py` exists
- `scripts/run_e2e_flow.sh` runs a live happy-path shell smoke test against the local API
- the backend still needs real route and service coverage in pytest

## 9. Automated shell smoke flow

From `backend/`:

```bash
./scripts/run_e2e_flow.sh
```

What it does:

1. Checks `/health`
2. Creates a student
3. Creates a survey
4. Verifies `/conversations/start`
5. Calls `/chat/suggestions`
6. Calls `/chat`
7. Calls `/proposals/finalize`
8. Fetches the created proposal

This is the fastest way to validate the backend in a real shell before connecting the frontend.

## 10. Recommended backend-only workflow

Use this loop until the backend is stable:

1. Start the database.
2. Run migrations.
3. Start the API.
4. Verify `/health`.
5. Run `./scripts/run_e2e_flow.sh`.
6. Add or update tests for every route you change.

## 11. Common problems

### Database connection refused

Check:

```bash
docker compose ps
```

The app expects Postgres on host port `5433`.

### Import errors like missing `fastapi` or `dotenv`

Your environment is not installed yet. Re-run:

```bash
uv pip install -r requirements.txt
```

### Ollama errors

If the chat or proposal endpoints fail and you are using the local model, check:

```bash
ollama list
```

The backend expects Ollama at `http://127.0.0.1:11434`.

### OpenAI errors

For backend-only development, keep:

```env
LLM_PROVIDER=mock
```

That avoids requiring `OPENAI_API_KEY` while you build the core backend.

## 12. What to do before frontend integration

Current recommendation:

- it is now reasonable to connect the frontend to the happy path
- keep backend changes behind the documented request/response contracts

Still missing before calling the backend fully hardened:

- route tests for the full flow
- clear error behavior for invalid IDs and missing records
- fuller request/response examples by frontend screen
