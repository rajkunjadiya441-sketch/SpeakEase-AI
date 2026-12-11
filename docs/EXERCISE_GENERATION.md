# LLM Exercise Generation & Reusable Library

## Architecture
Exercise generation is isolated in:
- `backend/app/services/llm_provider.py`: provider abstraction (`BaseLLMProvider`) with `OpenAICompatibleProvider` and `GeminiProvider` adapters.
- `backend/app/services/exercise_generation.py`: `ExerciseGenerationService` prompt builder, Pydantic output validation, target-relevance validation, duplicate detection, and `DRAFT` persistence.
- FastAPI route `POST /exercises/generate` delegates strictly to `ExerciseGenerationService` and never calls LLM APIs inline.

## Unconfigured Credentials Behavior
When `LLM_PROVIDER` or `LLM_API_KEY` is missing:
- The application remains fully operational.
- The predefined seeded exercise library (`is_library = true`) remains queryable and assignable.
- `POST /exercises/generate` returns HTTP `503` with an explicit configuration error. Mock exercises are never disguised as LLM output.

## Structured Output Contract & Validation
The LLM must return JSON matching `GeneratedExercisesPayload`:
- Required fields: `title`, `target_sound`, `level`, `difficulty`, `exercise_type`, `instructions`, `content.items`
- Validation checks:
  - Malformed JSON or empty responses -> HTTP `502`
  - Missing/invalid schema fields -> HTTP `502`
  - Target sound mismatch or irrelevant content items -> HTTP `502`
  - Provider timeout -> HTTP `504`
  - Provider rate limit -> HTTP `429`
  - Provider unavailable / bad credentials -> HTTP `503`
  - Duplicate check against existing exercises (case-insensitive title + sound/target match) skips duplicates cleanly (`skipped_duplicates`).
- Every persisted generated exercise starts with `status = "DRAFT"` and `generation_source = "LLM"`. Therapists must review and explicitly approve (`PATCH /exercises/{id}/approve`) before assignment.

## Predefined Reusable Exercise Library
`backend/app/database/seed.py` idempotently seeds 30 reusable library exercises covering:
- **Target sounds**: `/sh/`, `/th/`, `/r/`, `/s/`, `/l/`
- **Categories**: `SOUND_REPETITION`, `SYLLABLE_PRACTICE`, `WORD_REPETITION`, `MINIMAL_PAIRS`, `SENTENCE_READING`, `CONVERSATIONAL_PRACTICE`
- **Difficulty tiers** (kept separate from `level`): `BEGINNER`, `INTERMEDIATE`, `ADVANCED`
- **Phonetically verified items**: curated by pronunciation rather than naive spelling matches (e.g., `"ocean"` under `/sh/`, `"city"` under `/s/`).
