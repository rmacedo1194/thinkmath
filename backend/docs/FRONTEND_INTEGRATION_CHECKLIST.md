# Frontend Integration Checklist

This document defines what must be clear before the frontend team integrates with the backend, what is already validated, and what still needs confirmation.

## Current Backend Flow

The backend happy path is currently validated with this sequence:

1. `POST /api/v1/students`
2. `POST /api/v1/surveys`
3. `POST /api/v1/chat/suggestions`
4. `POST /api/v1/chat`
5. `POST /api/v1/proposals/finalize`

Also available:

- `POST /api/v1/conversations/start`
- `GET /api/v1/students/{student_id}`
- `GET /api/v1/surveys/student/{student_id}/latest`
- `GET /api/v1/conversations/{conversation_id}`
- `GET /api/v1/conversations/student/{student_id}`
- `GET /api/v1/proposals/{proposal_id}`
- `GET /api/v1/proposals/student/{student_id}`

## What Is Already Validated

- Local backend startup
- PostgreSQL connectivity
- Full happy-path flow with local Ollama model
- Text generation for initial suggestions and chat replies
- Structured JSON generation for final proposal output
- Manual shell flow using `scripts/run_e2e_flow.sh`

## What The Frontend Team Needs To Know

### 1. Survey ownership

The survey form belongs to the frontend.

The backend does not render or define UI questions. It only receives the normalized survey answers as JSON in `POST /api/v1/surveys`.

### 2. ID handoff rules

The frontend must manage and preserve these values across the session:

- `student_id`
- `conversation_id`
- `proposal_id`

Minimum requirement:

- Save `student_id` after creating the student
- Save `conversation_id` returned by `POST /api/v1/chat/suggestions`
- Save `proposal_id` returned by `POST /api/v1/proposals/finalize`

### 3. Multi-endpoint vs single-endpoint decision

The backend is currently designed as a multi-endpoint flow.

If the frontend team wants a single endpoint that orchestrates the full process, that is a product and backend design decision that still needs to be explicitly approved and implemented.

Current recommendation:

- Use the existing multi-endpoint flow first
- Only introduce an orchestrator endpoint if integration complexity becomes a real problem

### 4. Long-running requests

LLM-backed endpoints may take noticeably longer than CRUD endpoints, especially with local models.

Frontend expectations:

- `students`, `surveys`, and simple `GET` requests should feel fast
- `chat/suggestions`, `chat`, and `proposals/finalize` may take significantly longer
- The frontend should show loading states and handle retries or timeouts cleanly

## Remaining Validation Before Frontend Integration

### Backend contract validation

- Confirm the final JSON payload expected by `POST /api/v1/surveys`
- Confirm whether `POST /api/v1/students` remains required or whether the frontend will already know the student identity
- Confirm whether the frontend will use `POST /api/v1/chat/suggestions` to create the main working conversation
- Confirm whether `POST /api/v1/conversations/start` is actually needed by the UI flow

### Error-handling validation

- Invalid `student_id`
- Missing survey for a valid student
- Invalid or foreign `conversation_id`
- Proposal generation before any meaningful chat history exists
- LLM timeout or temporary provider unavailability

### Response contract validation

- Exact fields consumed by the frontend from each endpoint
- Whether extra fields should be hidden or ignored by the UI
- Whether response formatting from chat should be plain text only or may include markdown-like structure

### Environment validation

- Final frontend origin(s) to allow in CORS
- Local development base URL
- Staging or production base URL if needed later
- Selected LLM provider per environment

## Open Product Decisions

These items are not blockers for basic integration, but they should be decided early:

### 1. Authentication model

Current backend behavior is simple and ID-based.

Still undecided:

- no authentication for MVP
- token-based authentication
- school or user identity integration

### 2. Sentiment analytics

Sentiment analysis should be treated as internal analytics unless product requirements explicitly say otherwise.

Recommended rule:

- Do not expose raw sentiment scoring directly in the student-facing chat UI
- If kept, expose it only through internal reporting, admin tooling, or counselor/reviewer workflows

### 3. Conversation persistence UX

Still undecided:

- Is one conversation created per survey session?
- Can a student return and continue a previous conversation?
- Should the frontend list prior conversations or only keep the latest one?

## Recommended MVP Integration Scope

For the first frontend integration, keep the scope narrow:

1. Create student
2. Submit survey answers
3. Get initial suggestions
4. Continue chat
5. Finalize proposal
6. Show final proposal result

Do not block the first UI integration on:

- sentiment dashboards
- orchestrator endpoint redesign
- deployment concerns
- advanced authentication

## Suggested Next Backend Deliverables For Frontend Team

- One concise API contract document with request and response examples
- One frontend-oriented flow diagram or step list
- One list of expected error responses
- Final CORS values for the frontend environments
