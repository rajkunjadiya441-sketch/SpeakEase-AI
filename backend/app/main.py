<<<<<<< HEAD
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.assignments import router as assignments_router
from app.api.auth import router as auth_router
from app.api.exercises import router as exercises_router
from app.api.health import router as health_router
from app.api.patients import router as patients_router
from app.api.practice import router as practice_router
from app.api.speech import router as speech_router
from app.api.targets import router as targets_router
from app.config import MAX_UPLOAD_BYTES, get_cors_origins
from app.upload_limit import UploadLimitMiddleware

app = FastAPI(title="SpeakEase AI Backend", version="0.2.0")
app.add_middleware(UploadLimitMiddleware, max_bytes=MAX_UPLOAD_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)

app.include_router(health_router)
app.include_router(speech_router)
app.include_router(auth_router)
app.include_router(patients_router)
app.include_router(targets_router)
app.include_router(exercises_router)
app.include_router(assignments_router)
app.include_router(practice_router)
=======
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.health import router as health_router
from app.config import get_cors_origins, MAX_UPLOAD_BYTES
from app.api.speech import router as speech_router
from app.upload_limit import UploadLimitMiddleware

app = FastAPI(title="SpeakEase AI Backend", version="0.1.0")
app.add_middleware(UploadLimitMiddleware, max_bytes=MAX_UPLOAD_BYTES)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)
app.include_router(health_router)

app.include_router(speech_router)
>>>>>>> aa52cd6be43017eea85b92e3b033bc33873e5cc7
