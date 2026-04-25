# Student Research Chatbot Backend MVP

Production-ready FastAPI backend MVP for a chatbot that helps school students discover, refine, and formalize a research project topic.

## Tech Stack

- FastAPI
- PostgreSQL
- SQLAlchemy ORM
- Pydantic
- Alembic
- python-dotenv
- Uvicorn

## Docs

- [Backend docs index](./docs/README.md)
- [Implementation status](./docs/IMPLEMENTATION_STATUS.md)
- [Backend run and test guide](./docs/BACKEND_RUN_AND_TEST_GUIDE.md)

## Project Structure

```text
backend/
  app/
    main.py
    api/
    core/
    database/
    models/
    schemas/
    repositories/
    services/
    prompts/
  alembic/
  docs/
  tests/
  .env.example
  requirements.txt
  compose.yaml
  README.md
```

## What the MVP Includes

- Student registration using UUID primary keys
- Survey intake for interests, subjects, skills, methodology, time, and difficulty
- Conversation storage for multi-turn chatbot guidance
- Initial personalized topic suggestions based on survey context
- Proposal generation endpoint that turns conversation history into a structured research proposal
- PostgreSQL + Alembic migration setup
- CORS configuration for local frontend development
- Mock LLM mode for local development without an API key

## Setup

### 1. Create a virtual environment

```bash
cd /path/to/mvp
uv venv
source .venv/bin/activate
```

### 2. Install requirements with uv

```bash
cd backend
uv pip install -r requirements.txt
```

### 3. Configure environment variables

```bash
cp .env.example .env
```

By default, the project uses `LLM_PROVIDER=mock` so the API can be exercised without a real LLM. To enable OpenAI, set:

```env
LLM_PROVIDER=openai
OPENAI_API_KEY=your_key_here
LLM_MODEL=gpt-4.1-mini
```

To use a local Ollama model instead, set:

```env
LLM_PROVIDER=ollama
LLM_MODEL=gemma4:e4b
OLLAMA_BASE_URL=http://127.0.0.1:11434
```

Make sure the Ollama server is running and that the model is available locally, for example with `ollama list`.

### 4. Start PostgreSQL with Docker

```bash
docker compose up -d db
```

Docker Compose v2 prefers `compose.yaml` as the canonical file name. This repo now uses that name.

The container is published on host port `5433` to avoid conflicts with a locally installed PostgreSQL service.

### 5. Run database migrations

```bash
source ../.venv/bin/activate
alembic upgrade head
```

### 6. Run FastAPI locally

```bash
source ../.venv/bin/activate
uv run uvicorn app.main:app --reload
```

The API will be available at:

- `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

## Main Endpoints

### Health

- `GET /health`

### Students

- `POST /api/v1/students`
- `GET /api/v1/students`
- `GET /api/v1/students/{student_id}`

### Surveys

- `POST /api/v1/surveys`
- `GET /api/v1/surveys/{survey_id}`
- `GET /api/v1/surveys/student/{student_id}/latest`

### Conversations

- `POST /api/v1/conversations/start`
- `GET /api/v1/conversations/{conversation_id}`
- `GET /api/v1/conversations/student/{student_id}`

### Chat

- `POST /api/v1/chat/suggestions`
- `POST /api/v1/chat`

### Proposals

- `POST /api/v1/proposals/finalize`
- `GET /api/v1/proposals/{proposal_id}`
- `GET /api/v1/proposals/student/{student_id}`

## Example Flow

1. Create a student.
2. Submit a survey for that student.
3. Call `/api/v1/chat/suggestions` to generate initial research ideas.
4. Continue the discussion with `/api/v1/chat`.
5. Generate the final structured proposal with `/api/v1/proposals/finalize`.

## Running Tests

```bash
uv run pytest
```

## Notes

- Authentication is intentionally simple for this MVP. Endpoints use `student_id` supplied in the request or path.
- For local development, the mock provider keeps the backend usable before LLM credentials are configured.
- The OpenAI integration uses the Responses API through the official Python SDK. Reference: [Responses API docs](https://platform.openai.com/docs/api-reference/responses?lang=python)
- This repo currently uses `uv` with `requirements.txt`. It has not yet been migrated to a `pyproject.toml` and `uv.lock` workflow.
