# SpeakEase AI — Frontend Page-by-Page Testing Guide

Use this guide in **standalone Google Chrome** (or Edge) to test every page of the React frontend against the live FastAPI + Supabase PostgreSQL backend.

---

## 1. Required Credentials & Environment Setup

### A. Backend Environment (`backend/.env` or PowerShell Env)

| Variable | Required? | Purpose | Current / Demo Value |
| --- | --- | --- | --- |
| `DATABASE_URL` | **Yes** | Connects FastAPI/Alembic to Supabase PostgreSQL | Configured in `backend/.env` using IPv4 Session Pooler (`postgresql://postgres.<ref>:<url-encoded-password>@aws-0-<region>.pooler.supabase.com:5432/postgres?sslmode=require`) |
| `JWT_SECRET_KEY` | **Yes in prod** (auto-generated fallback in dev) | Signs HS256 JWT tokens | Set to a random secret in `backend/.env` |
| `ENABLE_DEMO_AUTH` | Recommended `true` for local/demo | Allows frontend auto-bootstrap via `POST /auth/demo-session` without a login wall | `true` |
| `DEMO_THERAPIST_EMAIL` | Optional | Default seeded therapist for `/auth/demo-session` | `rachel.hayes@speakease.example.com` |
| `LLM_PROVIDER` | **Optional** (required for AI generation) | Selects LLM adapter (`openai`, `openai_compatible`, or `gemini`) | Leave empty to test `503` error + predefined library |
| `LLM_API_KEY` | **Optional** (required for AI generation) | API key for the chosen LLM provider | Your OpenAI / Gemini key (never put in `ipd_frontend/.env.local`) |
| `LLM_MODEL` | Optional | Model override | Defaults: `gpt-4o-mini` (OpenAI) or `gemini-2.0-flash` (Gemini) |
| `CORS_ORIGINS` | **Yes** | Permits Vite origin to call FastAPI | `http://localhost:5173,http://127.0.0.1:5173` |

### B. Frontend Environment (`ipd_frontend/.env.local`)

| Variable | Required? | Purpose | Value |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | **Yes** | FastAPI backend URL | `http://127.0.0.1:8000` |
| `VITE_SPEECH_TIMEOUT_MS` | Optional | Timeout for `POST /speech/analyze` | `150000` |

> **Never put database passwords, JWT secrets, or LLM API keys inside `ipd_frontend/.env.local`.**

### C. Seeded Demo Accounts (Created by `backend/scripts/init_db.py`)

If `ENABLE_DEMO_AUTH=true`, the frontend automatically obtains a valid JWT for the seeded therapist on first API call. If you want to test **manual login** on `/therapist/settings` or via `/auth/login`:

- **Seeded Therapist**:
  - **Name**: `Dr. Rachel Hayes`
  - **Email**: `rachel.hayes@speakease.example.com`
  - **Password**: value of `SEED_DEMO_PASSWORD` (default `SpeakEaseDemo!2026` if `SEED_DEMO_PASSWORD` was not overridden when running `init_db.py`)
- **Seeded Patient Accounts** (same seed password):
  - `emma.w@example.com` (Emma Watson)
  - `liam.c@example.com` (Liam Carter)
  - `sophia.m@example.com` (Sophia Martinez)
  - `noah.b@example.com` (Noah Brooks)
- **Registering a New Therapist**: You can register a separate therapist via `POST /auth/register` (`http://127.0.0.1:8000/docs`) and sign in on `/therapist/settings` to verify **multi-therapist ownership isolation** (the second therapist sees `0` of Dr. Hayes's patients).

---

## 2. Startup Commands (If Servers Are Not Running)

```powershell
# 1. Initialize/seed database (idempotent)
& .\backend\.venv\Scripts\python.exe backend/scripts/init_db.py

# 2. Terminal 1 — Start FastAPI backend
& .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1

# 3. Terminal 2 — Start Vite frontend
npm --prefix ipd_frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Verify backend health: `Invoke-RestMethod http://127.0.0.1:8000/health` → `{"status":"ok","service":"speakease-ai-backend"}`.

---

## 3. Therapist Portal — Page-by-Page Testing & Expected Outputs

Open `http://127.0.0.1:5173` in standalone Chrome (defaults to `/therapist/dashboard`).

### 1. Dashboard — `/therapist/dashboard`
- **What to do**:
  1. Load the page and wait for data to populate.
  2. Click **Approve** on any exercise in *Exercises Awaiting Review & Approval* (e.g., *Minimal Contrast: Sip vs. Ship*).
  3. Click **Add Patient**, enter a name & email, and submit.
- **Expected output**:
  - Summary cards show real DB counts (`Total Patients: 4`, `Active Assignments: 2`, `Awaiting Approval: 1`, plus local `Practice Attempts`).
  - *Patients Needing Clinical Attention* shows `Liam Carter`.
  - *Patient Practice Overview* lists all seeded patients (`Emma Watson`, `Liam Carter`, `Sophia Martinez`, `Noah Brooks`).
  - Clicking **Approve** updates the exercise to `APPROVED` in PostgreSQL, decrements *Awaiting Approval* to `0`, and persists after pressing **F5** (page reload).
  - Adding a patient navigates to `/therapist/patients/<new-uuid>` and persists in Supabase.

### 2. Patients — `/therapist/patients`
- **What to do**:
  1. Search by name/email and filter by status (`Active`, `Needs Attention`, `New`).
  2. Click **Add Patient**, create a patient (e.g., `Maya Lin`, `maya.lin@example.com`), then refresh the browser (**F5**).
  3. Click the **Edit (pencil)** icon on a patient, change status or notes, save, and refresh (**F5**).
- **Expected output**:
  - Table shows each patient's UUID, status badge, `Assigned Targets`, and `Active Tasks` computed from PostgreSQL.
  - Created/edited patient remains present after a full browser reload and shows in Supabase `patients` table.
  - Duplicate email for the same therapist returns an inline `409` error message (never silently falls back to mock data).

### 3. Patient Profile — `/therapist/patients/:id`
- **What to do**:
  1. Open a patient (e.g., `Emma Watson`).
  2. Switch through all 5 tabs: **Overview**, **Targets**, **Exercises**, **Attempts**, **Progress & Adherence**.
  3. In **Targets**, click **Add Target**, create a target (e.g., `SOUND` → `/s/`, examples `sun, soap, bus`), save, edit it, and test deleting a temporary target.
  4. In **Exercises**, find any `DRAFT` exercise and click **Approve** or **Reject**.
- **Expected output**:
  - Header displays patient metadata and clinical notes.
  - **Targets** tab displays dynamic articulation/context fields and persists target CRUD in PostgreSQL across reloads.
  - **Exercises** tab shows `DRAFT` / `APPROVED` / `REJECTED` / `ASSIGNED` badges; approving changes status to `APPROVED` and reveals the **Assign** button; rejecting changes status to `REJECTED` and blocks assignment.
  - **Attempts** tab shows local browser attempts (recording playback uses IndexedDB).
  - **Progress & Adherence** shows factual counts (`Total Attempts`, `Completed Exercises`, `Targets Practised`) without fabricated pronunciation scores.

### 4. Targets — `/therapist/targets`
- **What to do**:
  1. Click the top target-type summary cards (`SOUND`, `WORD`, `PHRASE`, `EVERYDAY USE`, etc.) to filter.
  2. Filter by patient dropdown or search box.
  3. Click **Add Target**, choose a patient, choose a target type (notice dynamic fields change per type), submit, and reload (**F5**).
  4. Click **Generate Exercise** on a target card.
- **Expected output**:
  - Type counters and cards reflect live PostgreSQL targets (`6` initially).
  - Creating/editing/deleting persists across reloads.
  - **Generate Exercise** navigates to `/therapist/exercise-generator?patientId=...&targetId=...` with that patient & target pre-selected.

### 5. Exercise Generator — `/therapist/exercise-generator`
- **What to do (Case A — No LLM Key Configured)**:
  1. Select a patient with targets (e.g., `Emma Watson`) and a target (e.g., `/ʃ/` or `ship`).
  2. Select Practice Level, Difficulty Tier, Exercise Articulation Type, and click **Generate Structured Exercises**.
- **Expected output (Case A)**:
  - Backend returns HTTP `503` (`LLM exercise generation is not configured...`).
  - Page stays on Step 1, displays the amber configuration alert (never fakes AI output), and surfaces quick-select buttons from the **Predefined Exercise Library** (`GET /exercises?is_library=true`).
- **What to do (Case B — With `LLM_PROVIDER` + `LLM_API_KEY` Configured in `backend/.env`)**:
  1. Restart backend with `LLM_PROVIDER=openai` (or `gemini`) and `LLM_API_KEY=<key>`.
  2. Click **Generate Structured Exercises**.
  3. On Step 3, click **Edit Content**, modify title/prompt/instructions, and click **Save Edits**.
  4. Click **Approve Exercise** on one card and **Reject** on another.
- **Expected output (Case B)**:
  - Generated exercises are validated by Pydantic and saved to PostgreSQL with `status = DRAFT` and `generation_source = LLM`.
  - **Save Edits** calls `PUT /exercises/{id}` and persists edits.
  - **Approve Exercise** calls `PATCH /exercises/{id}/approve` (`status = APPROVED`) and reveals **Assign Now**.
  - **Reject** calls `PATCH /exercises/{id}/reject` (`status = REJECTED`) and disables assignment.

### 6. Exercise Assignment — `/therapist/assignments`
- **What to do**:
  1. Select a patient (e.g., `Maya Lin` or `Emma Watson`).
  2. Observe available `APPROVED` / `ASSIGNED` exercises (includes both target-linked exercises AND the 30 reusable library exercises across `/sh/`, `/th/`, `/r/`, `/s/`, `/l/`).
  3. Check 1+ exercises, select target repetitions (`3`, `5`, or `10`), set a due date today or later, and click **Assign Selected Task(s)**.
  4. Refresh (**F5**).
- **Expected output**:
  - Green confirmation banner appears; *Active Assignments in Progress* updates immediately and persists after reload.
  - Reusable library exercises can be assigned to multiple different patients without being locked to one patient.
  - Draft or rejected exercises do not appear / cannot be assigned (`400` if attempted via API).

### 7. Attempt Review — `/therapist/attempts` *(Browser-Local Module)*
- **What to do**:
  1. Filter attempts by patient or review status (`Pending review` / `Reviewed`).
  2. Enter therapist feedback text and click **Save Feedback & Mark Reviewed**.
- **Expected output**:
  - Feedback and `Reviewed` badge save in browser `localStorage` (`attemptService.js` is preserved unchanged; cloud recording storage is on hold).

### 8. Progress Analytics — `/therapist/progress`
- **What to do**:
  1. Load the page and inspect metrics, target practice volume bars, and patient adherence list.
- **Expected output**:
  - Displays real patient, target, and active assignment counts from PostgreSQL combined with local attempt counts.
  - Displays no fabricated GOP or pronunciation percentages.

### 9. Clinical Settings — `/therapist/settings`
- **What to do**:
  1. Update Therapist Name, Clinic Name, or Default Repetitions and click **Save Settings**.
  2. Test **Backend Authentication Session**: enter a registered email/password and click **Sign In**, or click **Demo Session**.
- **Expected output**:
  - Preferences save both locally and to `PATCH /auth/me/preferences` in PostgreSQL.
  - Invalid login shows `401 Invalid email or password.` without silent fallback.
  - Valid login updates the active JWT session (`speakease_access_token_v1`) and scopes all therapist pages to that account's patients.

---

## 4. Patient Portal — Page-by-Page Testing & Expected Outputs

Switch via the top-right **Switch to Patient** button (or open `http://127.0.0.1:5173/patient/home`).

### 10. Patient Home — `/patient/home`
- **What to do**:
  1. Use the top-right patient selector (`PortalSwitcher`) to pick `Emma Watson`.
  2. Inspect the welcome banner, *Today's Speech Practice* (if a daily practice set exists for that patient), and *Assigned For You*.
- **Expected output**:
  - Displays `Hello, Emma!` with real completion counts from PostgreSQL (`1 / 2 tasks completed` initially).
  - Shows Emma's seeded **Daily Practice Set** (*Today's Speech Practice*) and active assignments (*Word Mastery: "Ship"*).
  - Switching to a patient with newly assigned exercises shows those real assignments immediately.

### 11. Assigned Practice — `/patient/practice`
- **What to do**:
  1. Toggle tabs **All**, **To Do**, and **Completed**.
  2. Click **Instructions** or **Start Practice** on an assignment.
- **Expected output**:
  - Lists real PostgreSQL assignments with current `completedRepetitions / repetitions` and due dates.
  - Reusable library assignments render properly even when `target_id` is `null`.

### 12. Exercise Details — `/patient/practice/details/:id`
- **What to do**:
  1. Open an assigned exercise's instructions.
  2. Click **Play audio** on the model reference pronunciation player, then click **Start Practice Session**.
- **Expected output**:
  - Displays exercise title, instructions, expected prompt, IPA/phonetic cue, example words, and therapist articulation tips (when linked to a target).

### 13. Practice Session & Speech Analysis — `/patient/practice/session/:id?assignmentId=...`
- **What to do**:
  1. Allow microphone permission in standalone Chrome, click **Start Recording**, speak a short English sentence (e.g., `"Ship"` or `"I have three apples"`), and click **Stop Recording**.
  2. Preview playback, then click **Submit for Analysis** (first request may download/load `faster-whisper` tiny + `WhisperX` alignment models and take ~15–45s).
- **Expected output**:
  - Sends `multipart/form-data` (`file` + `expected_text`) to preserved `POST /speech/analyze`.
  - Displays recognized transcript, clickable word-level timestamps (seeking the original IndexedDB recording), increments `completedRepetitions` in PostgreSQL via `PUT /assignments/{id}`, and saves the attempt locally in browser storage/IndexedDB.

### 14. Practice History & Attempt Details — `/patient/history` & `/patient/history/:id` *(Browser-Local)*
- **What to do**:
  1. Open Practice History and click an attempt to open Attempt Details.
- **Expected output**:
  - Replays the locally persisted recording from IndexedDB and displays transcript, word timestamps, and any therapist feedback.

### 15. My Progress — `/patient/progress`
- **What to do**:
  1. Open `/patient/progress` for the selected patient.
- **Expected output**:
  - Shows completed assignments count from PostgreSQL alongside local attempt counts and review status badges, with zero fabricated pronunciation scores.

### 16. Profile & Settings — `/patient/profile`
- **What to do**:
  1. Switch active patient account, or click **Test Microphone**.
- **Expected output**:
  - Patient switcher lists real patients from PostgreSQL and switches the active patient portal context cleanly.
  - Microphone check requests `getUserMedia({ audio: true })` and stops tracks after 1.5s.

### 17. Demo Results Preview — `/patient/results-preview`
- **What to do**:
  1. Switch preview state selector between `completed`, `processing`, `unavailable`, and `error`.
- **Expected output**:
  - Renders labeled demo states cleanly for UI verification.

---

## 5. Quick Negative & Security Checks to Try

1. **No Silent Mock Fallback**: Stop the backend server temporarily and reload `/therapist/patients`.
   - **Expected**: A visible red error alert (`Could not reach the SpeakEase backend API...`) appears; mock data is NOT substituted.
2. **Ownership Isolation**: Register a second therapist via `POST /auth/register`, sign in on `/therapist/settings`, and open `/therapist/patients`.
   - **Expected**: Empty patient list (`0` patients); attempting to open Dr. Hayes's patient URL directly returns `403` error.
3. **API Docs Verification**: Open `http://127.0.0.1:8000/docs`, call `GET /patients` without clicking **Authorize**.
   - **Expected**: Returns HTTP `401 Not authenticated` / `Authentication required.`.
