# SpeakEase AI Database Schema

SpeakEase AI uses SQLAlchemy 2.0 ORM with Alembic migrations targeting **Supabase PostgreSQL** (`postgresql+psycopg://...`). All primary keys are UUIDs (`Uuid(as_uuid=True)`), JSON columns use PostgreSQL `JSONB` (with `JSON` variant for local SQLite testing), and timestamps are stored in UTC (`DateTime(timezone=True)`).

## Implemented Active Tables

### 1. `users`
Stores therapist, patient, and admin user accounts.
- `id` (UUID, PK)
- `name` (VARCHAR(255), NOT NULL)
- `email` (VARCHAR(255), UNIQUE, INDEXED, NOT NULL)
- `password_hash` (VARCHAR(255), NOT NULL — bcrypt hash, never exposed in API responses)
- `role` (VARCHAR(50), NOT NULL — `'therapist' | 'patient' | 'admin'`)
- `preferences` (JSONB/JSON, NOT NULL, default `{}`)
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL)

### 2. `patients`
Clinical patient records owned by a supervising therapist.
- `id` (UUID, PK)
- `therapist_id` (UUID, FK -> `users.id` ON DELETE CASCADE, INDEXED, NOT NULL)
- `user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, INDEXED, NULLABLE)
- `name` (VARCHAR(255), NOT NULL)
- `email` (VARCHAR(255), NOT NULL) — Unique per therapist (`uq_patients_therapist_email`)
- `phone` (VARCHAR(50), NOT NULL, default `""`)
- `status` (VARCHAR(50), NOT NULL — `'Active' | 'Needs Attention' | 'New' | 'Inactive' | 'Archived'`)
- `notes` (TEXT, NOT NULL, default `""`)
- `last_practice_date` (TIMESTAMPTZ, NULLABLE)
- `is_archived` (BOOLEAN, NOT NULL, default `false`)
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL)

### 3. `targets`
Patient-specific articulation and communication targets.
- `id` (UUID, PK)
- `patient_id` (UUID, FK -> `patients.id` ON DELETE CASCADE, INDEXED, NOT NULL)
- `target_type` (VARCHAR(50), NOT NULL — `'SOUND' | 'SYLLABLE' | 'WORD' | 'PHRASE' | 'SENTENCE' | 'EVERYDAY USE'`)
- `target_value` (VARCHAR(500), NOT NULL)
- `language` (VARCHAR(100), NOT NULL, default `'English (US)'`)
- `difficulty` (VARCHAR(50), NOT NULL)
- `description` (TEXT, NOT NULL, default `""`)
- `examples` (JSONB/JSON list, NOT NULL, default `[]`)
- `related_phrases` (TEXT, NOT NULL, default `""`)
- `context` (TEXT, NOT NULL, default `""`)
- `notes` (TEXT, NOT NULL, default `""`)
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL)

### 4. `exercises`
Reusable exercise library items (`is_library = true, target_id = NULL`) and target-specific/LLM-generated exercises. Reusable exercises are never permanently locked to a single patient; patient-specific assignments live in `assignments`.
- `id` (UUID, PK)
- `target_id` (UUID, FK -> `targets.id` ON DELETE SET NULL, INDEXED, NULLABLE)
- `created_by_user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, INDEXED, NULLABLE)
- `target_sound` (VARCHAR(50), INDEXED, NULLABLE — e.g. `/sh/`, `/th/`, `/r/`, `/s/`, `/l/`)
- `title` (VARCHAR(255), NOT NULL)
- `instructions` (TEXT, NOT NULL)
- `exercise_type` (VARCHAR(50), NOT NULL — `SOUND_REPETITION`, `SYLLABLE_PRACTICE`, `WORD_REPETITION`, `MINIMAL_PAIRS`, `SENTENCE_READING`, `CONVERSATIONAL_PRACTICE`, plus compatibility types)
- `difficulty` (VARCHAR(50), NOT NULL — `'BEGINNER' | 'INTERMEDIATE' | 'ADVANCED'`)
- `level` (VARCHAR(100), NOT NULL — separate from difficulty: `SOUND`, `SYLLABLE`, `WORD`, `PHRASE`, `SENTENCE`, `CONVERSATION`)
- `content` (JSONB/JSON, NOT NULL — `items`, `prompt`, `phonetic`, `exampleWords`, `referenceSentence`)
- `generation_source` (VARCHAR(50), NOT NULL — `'SEED' | 'MANUAL' | 'LLM'`)
- `status` (VARCHAR(50), NOT NULL — `'DRAFT' | 'APPROVED' | 'REJECTED' | 'ASSIGNED' | 'ARCHIVED'`)
- `is_library` (BOOLEAN, NOT NULL, default `false`)
- `approved_by_user_id`, `rejected_by_user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, NULLABLE)
- `approved_at`, `rejected_at` (TIMESTAMPTZ, NULLABLE)
- `rejection_reason` (TEXT, NULLABLE)
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL)

### 5. `assignments`
Links an approved/reusable exercise to a specific patient with repetition goals and due dates.
- `id` (UUID, PK)
- `patient_id` (UUID, FK -> `patients.id` ON DELETE CASCADE, INDEXED, NOT NULL)
- `exercise_id` (UUID, FK -> `exercises.id` ON DELETE RESTRICT, INDEXED, NOT NULL)
- `assigned_by_user_id` (UUID, FK -> `users.id` ON DELETE SET NULL, NULLABLE)
- `assigned_at` (TIMESTAMPTZ, NOT NULL)
- `due_date` (TIMESTAMPTZ, NULLABLE)
- `repetitions` (INTEGER, NOT NULL, CHECK `1 <= repetitions <= 50`)
- `completed_repetitions` (INTEGER, NOT NULL, default `0`, CHECK `>= 0`)
- `status` (VARCHAR(50), NOT NULL — `'PENDING' | 'IN_PROGRESS' | 'COMPLETED' | 'ARCHIVED'`)
- `created_at`, `updated_at` (TIMESTAMPTZ, NOT NULL)

### 6. `daily_practice_sets` & 7. `daily_practice_items`
- `daily_practice_sets`: `id`, `patient_id` (FK), `practice_date` (DATE, unique per `(patient_id, practice_date)`), `title`, `status` (`'ACTIVE' | 'COMPLETED' | 'ARCHIVED'`), `created_by_user_id`, timestamps.
- `daily_practice_items`: `id`, `practice_set_id` (FK ON DELETE CASCADE), `exercise_id` (FK ON DELETE RESTRICT), `assignment_id` (FK ON DELETE SET NULL), `order_index`, `target_repetitions` (`1..50`), `completed_repetitions`, `status` (`'PENDING' | 'IN_PROGRESS' | 'COMPLETED'`), timestamps.

## Future-Compatible Schema Foundations (On Hold)

These four tables are created by the Alembic migration for forward compatibility, while their processing pipelines and APIs remain excluded in this milestone:
- `attempts`: future server-side speech attempt & audio storage metadata
- `assessment_results`: future GOP / phoneme-level acoustic assessment metrics
- `progress`: future aggregated longitudinal progress snapshots
- `recommendations`: future personalized recommendation records
