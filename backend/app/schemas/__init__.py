from app.schemas.assignment import AssignmentCreate, AssignmentListResponse, AssignmentResponse, AssignmentUpdate
from app.schemas.auth import DemoSessionRequest, TokenResponse, UserLoginRequest, UserPreferencesUpdate, UserRegisterRequest, UserResponse
from app.schemas.exercise import (
    ExerciseCreate,
    ExerciseGenerateRequest,
    ExerciseGenerateResponse,
    ExerciseListResponse,
    ExerciseRejectRequest,
    ExerciseResponse,
    ExerciseUpdate,
    GeneratedExercisesPayload,
)
from app.schemas.patient import PatientCreate, PatientListResponse, PatientResponse, PatientUpdate
from app.schemas.practice import (
    DailyPracticeCreate,
    DailyPracticeItemInput,
    DailyPracticeItemResponse,
    DailyPracticeItemUpdate,
    DailyPracticeSetListResponse,
    DailyPracticeSetResponse,
)
from app.schemas.target import TargetCreate, TargetListResponse, TargetResponse, TargetUpdate

__all__ = [
    "AssignmentCreate",
    "AssignmentListResponse",
    "AssignmentResponse",
    "AssignmentUpdate",
    "DailyPracticeCreate",
    "DailyPracticeItemInput",
    "DailyPracticeItemResponse",
    "DailyPracticeItemUpdate",
    "DailyPracticeSetListResponse",
    "DailyPracticeSetResponse",
    "DemoSessionRequest",
    "ExerciseCreate",
    "ExerciseGenerateRequest",
    "ExerciseGenerateResponse",
    "ExerciseListResponse",
    "ExerciseRejectRequest",
    "ExerciseResponse",
    "ExerciseUpdate",
    "GeneratedExercisesPayload",
    "PatientCreate",
    "PatientListResponse",
    "PatientResponse",
    "PatientUpdate",
    "TargetCreate",
    "TargetListResponse",
    "TargetResponse",
    "TargetUpdate",
    "TokenResponse",
    "UserLoginRequest",
    "UserPreferencesUpdate",
    "UserRegisterRequest",
    "UserResponse",
]
