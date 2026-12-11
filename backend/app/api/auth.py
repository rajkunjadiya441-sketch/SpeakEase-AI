"""Authentication and user profile endpoints."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import DEMO_THERAPIST_EMAIL, ENABLE_DEMO_AUTH
from app.database.session import get_db
from app.models import Patient, User
from app.repositories import UserRepository
from app.schemas import (
    DemoSessionRequest,
    TokenResponse,
    UserLoginRequest,
    UserPreferencesUpdate,
    UserRegisterRequest,
    UserResponse,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegisterRequest, db: Session = Depends(get_db)) -> TokenResponse:
    repo = UserRepository(db)
    existing = repo.get_by_email(payload.email)
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )
    user = User(
        name=payload.name.strip(),
        email=payload.email.lower().strip(),
        password_hash=hash_password(payload.password),
        role=payload.role,
        preferences=payload.preferences,
    )
    created = repo.create(user)
    token = create_access_token(created.id, created.role, created.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(created))


@router.post("/login", response_model=TokenResponse)
def login(payload: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    repo = UserRepository(db)
    user = repo.get_by_email(payload.email)
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    token = create_access_token(user.id, user.role, user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.post("/demo-session", response_model=TokenResponse)
def demo_session(payload: DemoSessionRequest, db: Session = Depends(get_db)) -> TokenResponse:
    if not ENABLE_DEMO_AUTH:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo session authentication is disabled.",
        )
    repo = UserRepository(db)
    user: User | None = None
    if payload.role == "therapist":
        user = repo.get_by_email(DEMO_THERAPIST_EMAIL)
    elif payload.role == "patient":
        if payload.patient_id is not None:
            patient = db.get(Patient, payload.patient_id)
            if patient and patient.user_id:
                user = repo.get_by_id(patient.user_id)
        if user is None:
            user = repo.get_by_email("emma.w@example.com")

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Seeded demo user not found. Run database initialization and seed first.",
        )
    token = create_access_token(user.id, user.role, user.email)
    return TokenResponse(access_token=token, user=UserResponse.model_validate(user))


@router.get("/me", response_model=UserResponse)
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.patch("/me/preferences", response_model=UserResponse)
def update_preferences(
    payload: UserPreferencesUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    repo = UserRepository(db)
    if payload.name is not None:
        current_user.name = payload.name.strip()
    merged = dict(current_user.preferences or {})
    merged.update(payload.preferences)
    current_user.preferences = merged
    updated = repo.update(current_user)
    return UserResponse.model_validate(updated)
