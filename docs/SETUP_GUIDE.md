# SpeakEase AI Setup Guide

## Prerequisites
- Windows x64 (tested with Python 3.13.5 / 3.11.9, Node.js >= 20.19 or 22+)
- Google Chrome (for browser E2E tests and WebM playback verification)
- A Supabase PostgreSQL database URL (or local PostgreSQL / SQLite file for local development/testing)

## 1. Install Dependencies

### Backend
```powershell
python -m venv backend/.venv
& .\backend\.venv\Scripts\python.exe -m pip install --only-binary=:all: -r backend/requirements.txt
& .\backend\.venv\Scripts\python.exe -m pip check
```

### Alignment Environment (Separate)
Keep the WhisperX alignment environment isolated in `alignment/.venv` (see root `README.md` for `alignment/requirements-lock.txt`). Do NOT install alignment packages into `backend/.venv`.

### Frontend
```powershell
npm --prefix ipd_frontend ci
```

## 2. Configure Environment Variables
Copy `backend/.env.example` to `backend/.env` (or set PowerShell environment variables) and configure `DATABASE_URL`:
```powershell
$env:DATABASE_URL = "postgresql://postgres.<ref>:<password>@aws-0-<region>.pooler.supabase.com:6543/postgres"
# Optional for local dev without PostgreSQL:
# $env:DATABASE_URL = "sqlite:///./backend/speakease_dev.db"
$env:JWT_SECRET_KEY = "replace-with-a-random-32+-char-secret"
```
Copy `ipd_frontend/.env.example` to `ipd_frontend/.env.local`. Never place secrets in `VITE_*` variables.

## 3. Run Database Migrations & Seed Data
```powershell
cd backend
.\.venv\Scripts\alembic.exe upgrade head
cd ..
& .\backend\.venv\Scripts\python.exe backend/scripts/init_db.py
```
`init_db.py` applies migrations (`alembic upgrade head`) and idempotently seeds demo accounts, initial patients, targets, 30 reusable library exercises, initial assignments, and a daily practice set. Rerunning it does not duplicate rows.

## 4. Start Backend & Frontend
Terminal 1 (from repository root):
```powershell
& .\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --workers 1
```
Terminal 2 (from repository root):
```powershell
npm --prefix ipd_frontend run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

## 5. Run Automated Tests
```powershell
& .\backend\.venv\Scripts\python.exe -B -m unittest discover -s backend/tests -v
npm --prefix ipd_frontend run build
npm --prefix ipd_frontend run lint
# With Vite running on 127.0.0.1:5173:
npm --prefix ipd_frontend test
```
