#!/usr/bin/env bash

set -euo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
API_PREFIX="${API_PREFIX:-/api/v1}"

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT

print_step() {
  printf '\n==> %s\n' "$1"
}

pretty_json() {
  python3 -m json.tool
}

json_get() {
  local key="$1"
  python3 -c 'import json, sys; data = json.load(sys.stdin); print(data[sys.argv[1]])' "$key"
}

request() {
  local method="$1"
  local path="$2"
  local payload="${3:-}"
  local body_file="$TMP_DIR/response.json"
  local status_code

  if [[ -n "$payload" ]]; then
    status_code="$(
      curl -sS \
        -o "$body_file" \
        -w "%{http_code}" \
        -X "$method" \
        "${BASE_URL}${path}" \
        -H "Content-Type: application/json" \
        -d "$payload"
    )"
  else
    status_code="$(
      curl -sS \
        -o "$body_file" \
        -w "%{http_code}" \
        -X "$method" \
        "${BASE_URL}${path}"
    )"
  fi

  if [[ ! "$status_code" =~ ^2 ]]; then
    printf 'Request failed: %s %s -> HTTP %s\n' "$method" "$path" "$status_code" >&2
    cat "$body_file" >&2
    printf '\n' >&2
    exit 1
  fi

  cat "$body_file"
}

print_step "Health check"
request GET "/health" | tee "$TMP_DIR/health.json" | pretty_json

UNIQUE_SUFFIX="$(date +%s)"

print_step "Create student"
STUDENT_RESPONSE="$(
  request POST "${API_PREFIX}/students" "$(cat <<JSON
{
  "name": "E2E Student ${UNIQUE_SUFFIX}",
  "grade": "10th grade",
  "section": "A"
}
JSON
)"
)"
printf '%s' "$STUDENT_RESPONSE" | pretty_json
STUDENT_ID="$(printf '%s' "$STUDENT_RESPONSE" | json_get id)"
printf 'student_id=%s\n' "$STUDENT_ID"

print_step "Fetch student"
request GET "${API_PREFIX}/students/${STUDENT_ID}" | pretty_json

print_step "Create survey"
SURVEY_RESPONSE="$(
  request POST "${API_PREFIX}/surveys" "$(cat <<JSON
{
  "student_id": "${STUDENT_ID}",
  "favorite_subjects": ["Biology", "Technology"],
  "interests": ["AI", "health", "education"],
  "skills": ["teamwork", "communication"],
  "preferred_project_type": "research",
  "preferred_methodology": "survey",
  "available_time": "2 weeks",
  "difficulty_preference": "medium",
  "additional_notes": "I prefer something practical and feasible in school."
}
JSON
)"
)"
printf '%s' "$SURVEY_RESPONSE" | pretty_json
SURVEY_ID="$(printf '%s' "$SURVEY_RESPONSE" | json_get id)"
printf 'survey_id=%s\n' "$SURVEY_ID"

print_step "Fetch latest survey"
request GET "${API_PREFIX}/surveys/student/${STUDENT_ID}/latest" | pretty_json

print_step "Start explicit conversation endpoint"
START_CONVERSATION_RESPONSE="$(
  request POST "${API_PREFIX}/conversations/start" "$(cat <<JSON
{
  "student_id": "${STUDENT_ID}"
}
JSON
)"
)"
printf '%s' "$START_CONVERSATION_RESPONSE" | pretty_json
START_CONVERSATION_ID="$(printf '%s' "$START_CONVERSATION_RESPONSE" | json_get id)"
printf 'start_conversation_id=%s\n' "$START_CONVERSATION_ID"

print_step "List conversations after explicit start"
request GET "${API_PREFIX}/conversations/student/${STUDENT_ID}" | pretty_json

print_step "Generate initial suggestions with Gemma"
SUGGESTIONS_RESPONSE="$(
  request POST "${API_PREFIX}/chat/suggestions" "$(cat <<JSON
{
  "student_id": "${STUDENT_ID}",
  "additional_context": "Focus on practical topics that can be executed inside a school with limited time."
}
JSON
)"
)"
printf '%s' "$SUGGESTIONS_RESPONSE" | pretty_json
CHAT_CONVERSATION_ID="$(printf '%s' "$SUGGESTIONS_RESPONSE" | json_get conversation_id)"
printf 'chat_conversation_id=%s\n' "$CHAT_CONVERSATION_ID"

print_step "Continue chat"
CHAT_RESPONSE="$(
  request POST "${API_PREFIX}/chat" "$(cat <<JSON
{
  "student_id": "${STUDENT_ID}",
  "conversation_id": "${CHAT_CONVERSATION_ID}",
  "message": "I like the most practical option. Narrow it to something realistic for a two-week school project."
}
JSON
)"
)"
printf '%s' "$CHAT_RESPONSE" | pretty_json

print_step "Finalize structured proposal"
PROPOSAL_RESPONSE="$(
  request POST "${API_PREFIX}/proposals/finalize" "$(cat <<JSON
{
  "student_id": "${STUDENT_ID}",
  "conversation_id": "${CHAT_CONVERSATION_ID}"
}
JSON
)"
)"
printf '%s' "$PROPOSAL_RESPONSE" | pretty_json
PROPOSAL_ID="$(printf '%s' "$PROPOSAL_RESPONSE" | json_get id)"
printf 'proposal_id=%s\n' "$PROPOSAL_ID"

print_step "Fetch proposal"
request GET "${API_PREFIX}/proposals/${PROPOSAL_ID}" | pretty_json

print_step "List proposals for student"
request GET "${API_PREFIX}/proposals/student/${STUDENT_ID}" | pretty_json

print_step "Summary"
printf 'Health endpoint: ok\n'
printf 'Student created: %s\n' "$STUDENT_ID"
printf 'Survey created: %s\n' "$SURVEY_ID"
printf 'Conversation start endpoint verified: %s\n' "$START_CONVERSATION_ID"
printf 'LLM conversation verified: %s\n' "$CHAT_CONVERSATION_ID"
printf 'Proposal generated: %s\n' "$PROPOSAL_ID"
