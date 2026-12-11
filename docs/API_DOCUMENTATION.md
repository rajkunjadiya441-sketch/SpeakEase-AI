# SpeakEase AI API Documentation

Base URL (local): `http://127.0.0.1:8000`
Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`

## Authentication
Protected endpoints require `Authorization: Bearer <jwt>`.
- `POST /auth/register`: Register a `therapist` or `patient` account. Returns `201` with `{ "access_token", "token_type": "bearer", "user" }`.
- `POST /auth/login`: Authenticate with `{ "email", "password" }`.
- `POST /auth/demo-session`: Issues a demo JWT when `ENABLE_DEMO_AUTH=true` (disabled in production).
- `GET /auth/me`: Returns the current authenticated user (never returns `password_hash`).
- `PATCH /auth/me/preferences`: Updates user display name and preferences.

## Preserved Public / Speech Endpoints
- `GET /health` -> `200` `{"status": "ok", "service": "speakease-ai-backend"}`
- `POST /speech/analyze` -> Multipart `file` (WAV/WebM) + optional `expected_text`. Runs existing `faster-whisper` transcription and isolated `WhisperX` alignment.

## Patients (`/patients`)
Therapists can only access patients they own (`therapist_id == current_user.id`).
- `POST /patients` -> Create patient (`201`).
- `GET /patients?status=&search=&include_archived=false&skip=0&limit=100` -> Paginated `PatientListResponse`.
- `GET /patients/{id}` -> Single patient with target and active assignment counts.
- `PUT /patients/{id}` -> Update patient details/status/notes.
- `DELETE /patients/{id}` -> Soft-archives the patient (`is_archived = true`, `status = "Archived"`).

Sample create request:
```json
{
  "name": "Jordan Smith",
  "email": "jordan.smith@example.com",
  "phone": "(555) 010-1234",
  "status": "Active",
  "notes": "Focus on initial /sh/ words"
}
```

## Targets (`/targets`)
- `POST /targets` -> Create speech target for an owned patient.
- `GET /targets?patient_id=&target_type=&difficulty=&search=&skip=0&limit=100`
- `GET /targets/{id}`
- `PUT /targets/{id}`
- `DELETE /targets/{id}`

## Exercises & Approval (`/exercises`)
- `POST /exercises` -> Create manual exercise (initially `DRAFT`).
- `GET /exercises?sound=&target_id=&patient_id=&exercise_type=&difficulty=&level=&status=&is_library=&search=&skip=0&limit=100`
- `GET /exercises/{id}`
- `PUT /exercises/{id}` -> Edit draft or owned exercise.
- `DELETE /exercises/{id}` -> Deletes if unreferenced, or archives (`status = "ARCHIVED"`) if referenced by assignments/practice sets.
- `POST /exercises/generate` -> Generates structured exercises via configured LLM provider and persists them as `DRAFT`. Returns `503` if `LLM_PROVIDER`/`LLM_API_KEY` are not configured.
- `PATCH /exercises/{id}/approve` -> Therapist approves a `DRAFT` or `REJECTED` exercise (`status = "APPROVED"`, records `approved_by_user_id` and `approved_at`). Returns `409` on invalid transitions.
- `PATCH /exercises/{id}/reject` -> Therapist rejects a `DRAFT` or `APPROVED` exercise (`status = "REJECTED"`, records `rejected_by_user_id`, `rejected_at`, optional `reason`). Rejected exercises cannot be assigned.

## Assignments (`/assignments`)
- `POST /assignments` -> Assigns an `APPROVED` or reusable `ASSIGNED` exercise to an owned patient (`1 <= repetitions <= 50`, `due_date` today or later). Transitions `APPROVED` exercise to `ASSIGNED` transactionally.
- `GET /assignments?patient_id=&status=&skip=0&limit=100`
- `GET /assignments/{id}`
- `PUT /assignments/{id}` -> Update assignment (`increment_repetition: true` increments `completed_repetitions` and transitions `PENDING -> IN_PROGRESS -> COMPLETED`).

## Daily Practice Sets (`/practice/daily`)
- `GET /practice/daily?patient_id=&practice_date=&skip=0&limit=50`
- `POST /practice/daily` -> Creates a dated practice set (`patient_id`, `practice_date`, `title`, `items`) with approved exercises. Returns `409` on duplicate `(patient_id, practice_date)`.
- `GET /practice/daily/{id}` -> Returns set with ordered items and nested exercises.
- `PATCH /practice/daily/{id}/items/{item_id}` -> Increments or updates item repetitions and auto-completes the practice set when all items finish.
