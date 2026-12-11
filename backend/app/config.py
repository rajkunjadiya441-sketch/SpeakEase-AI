<<<<<<< HEAD
"""Environment configuration, with defaults for local Vite development."""
import math
import os
from pathlib import Path
import secrets

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = Path(__file__).resolve().parents[1]

# Load backend/.env if present without overriding explicit process environment variables.
_backend_env = BACKEND_DIR / ".env"
if _backend_env.is_file():
    load_dotenv(_backend_env, override=False)


def get_cors_origins() -> list[str]:
    value = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in value.split(",") if origin.strip()]


# Fail startup on invalid configuration rather than silently ignoring it.
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", "10485760"))
MAX_AUDIO_DURATION_SECONDS = float(os.getenv("MAX_AUDIO_DURATION_SECONDS", "30"))
if MAX_UPLOAD_BYTES <= 0 or not math.isfinite(MAX_AUDIO_DURATION_SECONDS) or MAX_AUDIO_DURATION_SECONDS <= 0:
    raise ValueError("Audio size and duration limits must be positive and finite.")


WHISPER_MODEL = os.getenv("WHISPER_MODEL", "tiny")
WHISPER_CPU_THREADS = int(os.getenv("WHISPER_CPU_THREADS", "2"))
_model_dir = Path(os.getenv("WHISPER_MODEL_DIR", "models"))
# Relative cache paths are resolved from the project root, independent of cwd.
WHISPER_MODEL_DIR = str(_model_dir if _model_dir.is_absolute() else PROJECT_ROOT / _model_dir)
if not WHISPER_MODEL.strip() or WHISPER_CPU_THREADS <= 0:
    raise ValueError("WHISPER_MODEL must be nonempty and WHISPER_CPU_THREADS positive.")


_alignment_python = Path(os.getenv("ALIGNMENT_PYTHON", "alignment/.venv/Scripts/python.exe"))
ALIGNMENT_PYTHON = _alignment_python if _alignment_python.is_absolute() else PROJECT_ROOT / _alignment_python
ALIGNMENT_TIMEOUT_SECONDS = float(os.getenv("ALIGNMENT_TIMEOUT_SECONDS", "120"))
if not math.isfinite(ALIGNMENT_TIMEOUT_SECONDS) or ALIGNMENT_TIMEOUT_SECONDS <= 0:
    raise ValueError("ALIGNMENT_TIMEOUT_SECONDS must be positive and finite.")


# Database configuration (never hardcode credentials).
SQL_ECHO = os.getenv("SQL_ECHO", "false").lower() == "true"


def get_database_url() -> str:
    return os.getenv("DATABASE_URL", "").strip()


# Authentication & JWT configuration.
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
_EPHEMERAL_JWT_SECRET = secrets.token_urlsafe(32)
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256").strip() or "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))
if JWT_EXPIRE_MINUTES <= 0:
    raise ValueError("JWT_EXPIRE_MINUTES must be positive.")

ENABLE_DEMO_AUTH = os.getenv("ENABLE_DEMO_AUTH", "true").lower() == "true"
DEMO_THERAPIST_EMAIL = os.getenv("DEMO_THERAPIST_EMAIL", "rachel.hayes@speakease.example.com").strip()


def get_jwt_secret() -> str:
    configured = os.getenv("JWT_SECRET_KEY", "").strip()
    if configured:
        return configured
    if APP_ENV == "production":
        raise RuntimeError("JWT_SECRET_KEY must be set in production.")
    return _EPHEMERAL_JWT_SECRET


# LLM Exercise Generation configuration (never hardcode API keys).
def get_llm_settings() -> dict:
    timeout = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))
    max_count = int(os.getenv("MAX_GENERATED_EXERCISES", "5"))
    return {
        "provider": os.getenv("LLM_PROVIDER", "").strip().lower(),
        "api_key": os.getenv("LLM_API_KEY", "").strip(),
        "model": os.getenv("LLM_MODEL", "").strip(),
        "base_url": os.getenv("LLM_BASE_URL", "").strip(),
        "timeout_seconds": timeout if math.isfinite(timeout) and timeout > 0 else 45.0,
        "max_generated_exercises": max_count if 1 <= max_count <= 20 else 5,
    }
=======
"""Environment configuration, with defaults for local Vite development."""
import os
from pathlib import Path


def get_cors_origins() -> list[str]:
    value = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
    return [origin.strip() for origin in value.split(",") if origin.strip()]


# Fail startup on invalid configuration rather than silently ignoring it.
import math

MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_BYTES", "10485760"))
MAX_AUDIO_DURATION_SECONDS = float(os.getenv("MAX_AUDIO_DURATION_SECONDS", "30"))
if MAX_UPLOAD_BYTES <= 0 or not math.isfinite(MAX_AUDIO_DURATION_SECONDS) or MAX_AUDIO_DURATION_SECONDS <= 0:
    raise ValueError("Audio size and duration limits must be positive and finite.")


WHISPER_MODEL = os.getenv("WHISPER_MODEL", "tiny")
WHISPER_CPU_THREADS = int(os.getenv("WHISPER_CPU_THREADS", "2"))
_model_dir = Path(os.getenv("WHISPER_MODEL_DIR", "models"))
# Relative cache paths are resolved from the project root, independent of cwd.
WHISPER_MODEL_DIR = str(_model_dir if _model_dir.is_absolute() else Path(__file__).resolve().parents[2] / _model_dir)
if not WHISPER_MODEL.strip() or WHISPER_CPU_THREADS <= 0:
    raise ValueError("WHISPER_MODEL must be nonempty and WHISPER_CPU_THREADS positive.")


PROJECT_ROOT = Path(__file__).resolve().parents[2]
_alignment_python = Path(os.getenv("ALIGNMENT_PYTHON", "alignment/.venv/Scripts/python.exe"))
ALIGNMENT_PYTHON = _alignment_python if _alignment_python.is_absolute() else PROJECT_ROOT / _alignment_python
ALIGNMENT_TIMEOUT_SECONDS = float(os.getenv("ALIGNMENT_TIMEOUT_SECONDS", "120"))
if not math.isfinite(ALIGNMENT_TIMEOUT_SECONDS) or ALIGNMENT_TIMEOUT_SECONDS <= 0:
    raise ValueError("ALIGNMENT_TIMEOUT_SECONDS must be positive and finite.")
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
