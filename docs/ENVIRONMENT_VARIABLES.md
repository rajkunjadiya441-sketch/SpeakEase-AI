# Environment Variables

## Backend (`backend/.env` or Process Environment)

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes (for DB routes) | `""` | Supabase PostgreSQL (`postgresql://...` or `postgres://...`) or SQLite test URL |
| `SQL_ECHO` | No | `false` | Log SQL statements when `true` |
| `APP_ENV` | No | `development` | `production` requires `JWT_SECRET_KEY` to be explicitly set |
| `JWT_SECRET_KEY` | Prod: Yes | Ephemeral random (dev) | HS256 signing key for JWT tokens |
| `JWT_ALGORITHM` | No | `HS256` | JWT signing algorithm |
| `JWT_EXPIRE_MINUTES` | No | `480` | JWT token lifetime in minutes |
| `ENABLE_DEMO_AUTH` | No | `true` | Enables `POST /auth/demo-session` for local demo/testing (`false` in production) |
| `DEMO_THERAPIST_EMAIL` | No | `rachel.hayes@speakease.example.com` | Seeded therapist account email for demo session |
| `SEED_DEMO_PASSWORD` | No | Dev default in `seed.py` | Password hashed for seeded demo accounts |
| `LLM_PROVIDER` | Optional | `""` | `openai`, `openai_compatible`, or `gemini` |
| `LLM_API_KEY` | Optional | `""` | API key for the configured LLM provider |
| `LLM_MODEL` | Optional | Provider default | Model ID (e.g. `gpt-4o-mini` or `gemini-2.0-flash`) |
| `LLM_BASE_URL` | Optional | Provider default | Custom base URL for OpenAI-compatible endpoints |
| `LLM_TIMEOUT_SECONDS` | No | `45` | HTTP timeout for LLM generation calls |
| `MAX_GENERATED_EXERCISES` | No | `5` | Maximum exercises generated per request |
| `CORS_ORIGINS` | No | `http://localhost:5173,http://127.0.0.1:5173` | Comma-separated allowed browser origins |
| `MAX_UPLOAD_BYTES` | No | `10485760` | Max audio upload size (10 MiB) |
| `MAX_AUDIO_DURATION_SECONDS` | No | `30` | Max audio duration in seconds |
| `WHISPER_MODEL` | No | `tiny` | Faster-Whisper model size |
| `WHISPER_CPU_THREADS` | No | `2` | CPU threads for transcription |
| `WHISPER_MODEL_DIR` | No | `models` | Model cache directory |
| `ALIGNMENT_PYTHON` | No | `alignment/.venv/Scripts/python.exe` | Isolated WhisperX interpreter path |
| `ALIGNMENT_TIMEOUT_SECONDS` | No | `120` | Subprocess timeout for WhisperX alignment |

## Frontend (`ipd_frontend/.env.local`)

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `VITE_API_BASE_URL` | No | `http://127.0.0.1:8000` | FastAPI backend origin |
| `VITE_SPEECH_TIMEOUT_MS` | No | `150000` | Request timeout for `/speech/analyze` |

Never store passwords, JWT secrets, database credentials, or LLM API keys in frontend `VITE_*` variables.
