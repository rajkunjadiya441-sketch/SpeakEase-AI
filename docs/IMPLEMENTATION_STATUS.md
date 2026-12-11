# SpeakEase AI Implementation Status

## Completed in Current Milestone
- **Database Infrastructure & ORM**: SQLAlchemy 2.0 models (`users`, `patients`, `targets`, `exercises`, `assignments`, `daily_practice_sets`, `daily_practice_items`) plus future-compatible schema foundations (`attempts`, `assessment_results`, `progress`, `recommendations`), Alembic migrations (`16c6ba2ab50e_initial_schema`), and idempotent seed script (`backend/scripts/init_db.py`).
- **Authentication & Authorization**: Bcrypt password hashing, HS256 JWT tokens, RBAC (`therapist`, `patient`, `admin`), and strict therapist ownership / patient access enforcement on all protected APIs.
- **Patient, Target & Exercise CRUD APIs**: Full REST endpoints (`/patients`, `/targets`, `/exercises`) with pagination, filtering, validation, and archival rules.
- **Reusable Exercise Library**: 30 phonetically verified seed exercises across `/sh/`, `/th/`, `/r/`, `/s/`, `/l/`, all 6 exercise categories, and 3 separate difficulty tiers (`BEGINNER`, `INTERMEDIATE`, `ADVANCED`).
- **LLM Exercise Generation Service**: Provider-abstracted `ExerciseGenerationService` (`POST /exercises/generate`) with Pydantic schema validation, target relevance validation, duplicate detection, `DRAFT`-only persistence, and explicit `503` configuration error when LLM credentials are absent.
- **Therapist Approval, Assignment & Daily Practice APIs**: `PATCH /exercises/{id}/approve`, `PATCH /exercises/{id}/reject`, `POST/GET/PUT /assignments`, and `GET/POST /practice/daily` + item progress tracking.
- **Frontend–Backend Integration**: `apiClient.js`, `patientService.js`, `targetService.js`, `exerciseService.js`, `assignmentService.js`, `practiceService.js`, `progressService.js`, `authService.js`, and existing therapist/patient pages connected to real backend APIs without redesigning the UI or adding silent mock fallbacks.
- **Preserved Speech Pipeline**: Existing `GET /health`, `POST /speech/analyze` (faster-whisper + isolated WhisperX subprocess), `speechService.js`, `attemptService.js`, and `recordingStore.js` remain intact.

## Known Limitations & Environment Status
- Live Supabase PostgreSQL and external LLM API keys were not supplied in this workspace environment; SQLAlchemy/Alembic migrations, constraints, seeds, and full-stack browser persistence were verified against local SQLite databases, and PostgreSQL dialect compatibility (`postgresql+psycopg`, `JSONB`, UUIDs) is configured via `DATABASE_URL`.
- Real audio inference (`check_integrated_http.py`, `alignment/.venv`) was not re-run in this milestone because speech pipeline files were preserved unchanged.

## Modules Explicitly On Hold (Not Implemented)
1. **Speech result persistence & cloud recording integration**: `attempts` and Supabase Storage recording upload workflows are NOT active; attempt metadata and audio Blobs remain browser-local (`localStorage` + `IndexedDB`) in `attemptService.js` and `recordingStore.js`.
2. **Personalized recommendation engine / GOP scoring**: Phoneme-level acoustic assessment, GOP scoring, AI feedback generation from assessments, and automated difficulty adaptation remain pending for a future milestone.
