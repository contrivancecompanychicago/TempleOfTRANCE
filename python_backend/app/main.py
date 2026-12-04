"""FastAPI starter app for the Temple of TRANCE wellness game.

Local prototype only. Add real user authentication and review data protection
before deploying or processing real health information.
"""

from __future__ import annotations

import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Generator, Literal

from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, LargeBinary, String, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from .gamification import (
    activity_items_for_steps,
    calculate_drowsy_power,
    glucose_logging_reward,
    time_in_range_percentage,
)
from .health_client import HealthProviderNotConfigured, fetch_health_data, oauth_flow

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./temple_wellness.sqlite3")
SESSION_SECRET = os.getenv("SESSION_SECRET", "")
TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""


class OAuthCredential(Base):
    """Encrypted OAuth credentials associated with a signed browser session."""

    __tablename__ = "oauth_credentials"

    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    encrypted_json: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create local prototype tables on startup."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(
    title="Temple of TRANCE Wellness Companion (Prototype)",
    version="0.1.0",
    lifespan=lifespan,
)
if SESSION_SECRET:
    app.add_middleware(
        SessionMiddleware,
        secret_key=SESSION_SECRET,
        https_only=os.getenv("COOKIE_HTTPS_ONLY", "true").lower() == "true",
        same_site="lax",
        session_cookie="temple_session",
    )


def get_db() -> Generator[Session, None, None]:
    """Yield a short-lived SQLAlchemy session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_fernet() -> Fernet:
    """Load encryption key or fail closed before storing/accessing tokens."""
    if not TOKEN_ENCRYPTION_KEY:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is not configured.")
    try:
        return Fernet(TOKEN_ENCRYPTION_KEY.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is invalid.") from exc


def get_owner_id(request: Request) -> str:
    """Get/create a pseudonymous local browser-session key.

    This is not authentication. It is only suitable for a local single-user demo
    until real identity, authorization, consent, and account lifecycle are added.
    """
    owner_id = request.session.get("owner_id")
    if not owner_id:
        owner_id = secrets.token_urlsafe(24)
        request.session["owner_id"] = owner_id
    return owner_id


def load_credentials(owner_id: str, db: Session, fernet: Fernet):
    """Decrypt authorized-user credentials from local SQLite."""
    row = db.get(OAuthCredential, owner_id)
    if row is None:
        raise HTTPException(status_code=401, detail="Connect a provider account first.")
    from google.oauth2.credentials import Credentials

    try:
        raw = fernet.decrypt(row.encrypted_json).decode("utf-8")
        credentials = Credentials.from_authorized_user_info(json.loads(raw))
    except (InvalidToken, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail="Stored credentials could not be decrypted.") from exc

    if credentials.expired and credentials.refresh_token:
        from google.auth.transport.requests import Request as GoogleAuthRequest

        try:
            credentials.refresh(GoogleAuthRequest())
            row.encrypted_json = fernet.encrypt(credentials.to_json().encode("utf-8"))
            row.updated_at = datetime.now(timezone.utc)
            db.commit()
        except Exception as exc:  # Provider failures must not leak token details.
            raise HTTPException(status_code=502, detail="Provider token refresh failed.") from exc
    return credentials


class SleepScoreRequest(BaseModel):
    sleep_minutes: int = Field(ge=0, le=1_440)
    recent_sleep_minutes: list[int] = Field(default_factory=list, max_length=30)


class StepsRequest(BaseModel):
    steps: int = Field(ge=0, le=500_000)


class LoggingRewardRequest(BaseModel):
    consecutive_logging_days: int = Field(ge=0, le=36_500)


class TimeInRangeRequest(BaseModel):
    readings_mg_dl: list[float] = Field(min_length=1, max_length=10_000)


@app.get("/health")
def health() -> dict[str, str]:
    """Simple liveness endpoint; reveals no provider or secret configuration."""
    return {"status": "ok"}


@app.get("/auth/login")
def auth_login(request: Request):
    """Begin OAuth authorization with signed-session state/CSRF protection."""
    if not SESSION_SECRET:
        raise HTTPException(status_code=503, detail="SESSION_SECRET is not configured.")
    try:
        flow = oauth_flow()
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    authorization_url, state = flow.authorization_url(
        access_type="offline",
        include_granted_scopes="true",
        prompt="consent",
    )
    request.session["oauth_state"] = state
    get_owner_id(request)
    return RedirectResponse(authorization_url, status_code=302)


@app.get("/auth/callback")
def auth_callback(request: Request, db: Session = Depends(get_db)):
    """Exchange OAuth code, verify state, and encrypt credentials at rest."""
    expected_state = request.session.get("oauth_state")
    returned_state = request.query_params.get("state")
    if not expected_state or not returned_state or not secrets.compare_digest(expected_state, returned_state):
        raise HTTPException(status_code=400, detail="OAuth state validation failed.")
    if request.query_params.get("error"):
        request.session.pop("oauth_state", None)
        raise HTTPException(status_code=400, detail="Provider authorization was not completed.")

    try:
        flow = oauth_flow(state=expected_state)
        flow.fetch_token(authorization_response=str(request.url))
        fernet = get_fernet()
        owner_id = get_owner_id(request)
        credentials_json = flow.credentials.to_json().encode("utf-8")
        encrypted_json = fernet.encrypt(credentials_json)
        row = db.get(OAuthCredential, owner_id)
        if row is None:
            row = OAuthCredential(owner_id=owner_id, encrypted_json=encrypted_json,
                                  updated_at=datetime.now(timezone.utc))
            db.add(row)
        else:
            row.encrypted_json = encrypted_json
            row.updated_at = datetime.now(timezone.utc)
        db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        # Do not expose provider response bodies, authorization codes, or tokens.
        raise HTTPException(status_code=502, detail="OAuth callback could not be completed.") from exc
    finally:
        request.session.pop("oauth_state", None)

    return JSONResponse({
        "status": "connected",
        "message": "OAuth completed. Health data reads remain disabled until a provider API is verified and implemented.",
    })


@app.post("/api/gamification/sleep-score")
def sleep_score(payload: SleepScoreRequest):
    """Return an illustrative sleep companion score, not a clinical metric."""
    reward = calculate_drowsy_power(payload.sleep_minutes, payload.recent_sleep_minutes)
    return {"drowsy_power": reward.drowsy_power, "companion_xp": reward.companion_xp}


@app.post("/api/gamification/steps-reward")
def steps_reward(payload: StepsRequest):
    """Return prototype item rewards, capped and unrelated to glucose."""
    return activity_items_for_steps(payload.steps)


@app.post("/api/gamification/logging-reward")
def logging_reward(payload: LoggingRewardRequest):
    """Reward logging cadence only; readings and their values are not accepted."""
    return glucose_logging_reward(payload.consecutive_logging_days)


@app.post("/api/gamification/time-in-range")
def time_in_range(payload: TimeInRangeRequest):
    """Return informational percentage only; never use it to award/deny rewards."""
    return {
        "time_in_range_percent": time_in_range_percentage(payload.readings_mg_dl),
        "reward_effect": "none",
        "note": "Informational only; this app does not set personal targets or provide medical advice.",
    }


@app.get("/api/health/{data_type}")
def read_health_data(
    data_type: Literal["sleep", "steps-list", "blood-glucose"],
    request: Request,
    start_time: str | None = None,
    end_time: str | None = None,
    db: Session = Depends(get_db),
):
    """Provider adapter placeholder for the requested health data types."""
    owner_id = get_owner_id(request)
    credentials = load_credentials(owner_id, db, get_fernet())
    try:
        return fetch_health_data(credentials, data_type, start_time, end_time)
    except HealthProviderNotConfigured as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.exception_handler(ValueError)
def validation_error_handler(_: Request, exc: ValueError):
    """Return safe validation errors for pure gamification calculations."""
    return JSONResponse(status_code=422, content={"detail": str(exc)})
