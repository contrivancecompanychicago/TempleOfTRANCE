"""FastAPI starter API for Temple of TRANCE wellness companion.

Local prototype only. It is not a clinical application or identity system.
"""

from __future__ import annotations

import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Generator, Literal
from urllib.parse import urljoin

import httpx
from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, LargeBinary, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from gamification import (
    activity_items_for_steps,
    calculate_drowsy_power,
    glucose_logging_reward,
    time_in_range_percentage,
)
from health_client import HealthProviderNotConfigured, fetch_health_data, oauth_flow

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./temple_wellness.sqlite3")
SESSION_SECRET = os.getenv("SESSION_SECRET", "")
TOKEN_ENCRYPTION_KEY = os.getenv("TOKEN_ENCRYPTION_KEY", "")
POKEAPI_BASE_URL = os.getenv("POKEAPI_BASE_URL", "https://pokeapi.co/api/v2").rstrip("/")
POKEMON_CACHE_TTL_SECONDS = max(60, int(os.getenv("POKEMON_CACHE_TTL_SECONDS", "86400")))
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""


class OAuthCredential(Base):
    """Encrypted provider credentials indexed by a local browser session key."""

    __tablename__ = "oauth_credentials"
    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    encrypted_json: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PokemonCache(Base):
    """Cached PokéAPI response to reduce repeat calls."""

    __tablename__ = "pokemon_cache"
    cache_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create local SQLite tables for the prototype."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Temple of TRANCE API", version="0.1.0", lifespan=lifespan)
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if x.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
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
    """Yield and close a SQLAlchemy session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_owner_id(request: Request) -> str:
    """Return a pseudonymous local session key (not authenticated user identity)."""
    owner = request.session.get("owner_id")
    if not owner:
        owner = secrets.token_urlsafe(24)
        request.session["owner_id"] = owner
    return owner


def get_fernet() -> Fernet:
    """Get configured token encryption key; fail closed if absent or invalid."""
    if not TOKEN_ENCRYPTION_KEY:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is not configured.")
    try:
        return Fernet(TOKEN_ENCRYPTION_KEY.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is invalid.") from exc


def credentials_for(owner: str, db: Session, fernet: Fernet):
    """Decrypt credentials and refresh access token when possible."""
    row = db.get(OAuthCredential, owner)
    if row is None:
        raise HTTPException(status_code=401, detail="Connect a provider account first.")
    from google.oauth2.credentials import Credentials

    try:
        info = json.loads(fernet.decrypt(row.encrypted_json).decode("utf-8"))
        credentials = Credentials.from_authorized_user_info(info)
    except (InvalidToken, ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(status_code=500, detail="Stored credentials could not be decrypted.") from exc
    if credentials.expired and credentials.refresh_token:
        from google.auth.transport.requests import Request as GoogleAuthRequest

        try:
            credentials.refresh(GoogleAuthRequest())
            row.encrypted_json = fernet.encrypt(credentials.to_json().encode())
            row.updated_at = datetime.now(timezone.utc)
            db.commit()
        except Exception as exc:
            raise HTTPException(status_code=502, detail="Provider token refresh failed.") from exc
    return credentials


class SleepRequest(BaseModel):
    sleep_minutes: int = Field(ge=0, le=1440)
    recent_sleep_minutes: list[int] = Field(default_factory=list, max_length=30)


class StepsRequest(BaseModel):
    steps: int = Field(ge=0, le=500_000)


class LoggingRequest(BaseModel):
    consecutive_logging_days: int = Field(ge=0, le=36_500)


class RangeRequest(BaseModel):
    readings_mg_dl: list[float] = Field(default_factory=list, max_length=10_000)


@app.get("/health")
def health() -> dict[str, str]:
    """Liveness endpoint."""
    return {"status": "ok"}


@app.get("/auth/login")
def auth_login(request: Request):
    """Start OAuth with a signed-session state value for CSRF protection."""
    if not SESSION_SECRET:
        raise HTTPException(status_code=503, detail="SESSION_SECRET is not configured.")
    try:
        flow = oauth_flow()
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    url, state = flow.authorization_url(access_type="offline", include_granted_scopes="true", prompt="consent")
    request.session["oauth_state"] = state
    get_owner_id(request)
    return RedirectResponse(url, status_code=302)


@app.get("/auth/callback")
def auth_callback(request: Request, db: Session = Depends(get_db)):
    """Validate state, exchange OAuth code, and persist encrypted credentials."""
    expected = request.session.get("oauth_state")
    returned = request.query_params.get("state", "")
    if not expected or not returned or not secrets.compare_digest(expected, returned):
        raise HTTPException(status_code=400, detail="OAuth state validation failed.")
    if request.query_params.get("error"):
        request.session.pop("oauth_state", None)
        raise HTTPException(status_code=400, detail="Provider authorization was not completed.")
    try:
        flow = oauth_flow(state=expected)
        flow.fetch_token(authorization_response=str(request.url))
        fernet = get_fernet()
        owner = get_owner_id(request)
        encrypted = fernet.encrypt(flow.credentials.to_json().encode("utf-8"))
        row = db.get(OAuthCredential, owner)
        if row is None:
            db.add(OAuthCredential(owner_id=owner, encrypted_json=encrypted,
                                   updated_at=datetime.now(timezone.utc)))
        else:
            row.encrypted_json = encrypted
            row.updated_at = datetime.now(timezone.utc)
        db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail="OAuth callback could not be completed.") from exc
    finally:
        request.session.pop("oauth_state", None)
    return {"status": "connected", "health_data_enabled": False,
            "message": "Health API adapter must be verified and implemented before data access."}


@app.get("/api/health/{data_type}")
def read_health_data(
    data_type: Literal["sleep", "steps-list", "blood-glucose"],
    request: Request,
    db: Session = Depends(get_db),
):
    """Reserved provider route, disabled until a real API adapter is verified."""
    try:
        return fetch_health_data(credentials_for(get_owner_id(request), db, get_fernet()), data_type)
    except HealthProviderNotConfigured as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/pokemon/{identifier}")
async def get_pokemon(identifier: str, db: Session = Depends(get_db)):
    """Fetch/cached Pokémon metadata, sprite, types, and evolution-chain URL."""
    key = identifier.strip().lower()
    if not key or len(key) > 80 or not all(c.isalnum() or c == "-" for c in key):
        raise HTTPException(status_code=400, detail="Invalid Pokémon identifier.")
    cache_key = f"pokemon:{key}"
    cached = db.get(PokemonCache, cache_key)
    now = datetime.now(timezone.utc)
    if cached:
        expires = cached.expires_at
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if expires > now:
            return json.loads(cached.payload)

    pokemon_url = f"{POKEAPI_BASE_URL}/pokemon/{key}"
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
            response = await client.get(pokemon_url)
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Pokémon not found.")
            response.raise_for_status()
            pokemon = response.json()
            species_url = pokemon.get("species", {}).get("url")
            if not species_url or not species_url.startswith("https://pokeapi.co/api/v2/"):
                raise HTTPException(status_code=502, detail="PokéAPI returned invalid species metadata.")
            species_response = await client.get(species_url)
            species_response.raise_for_status()
            species = species_response.json()
            evolution_url = species.get("evolution_chain", {}).get("url")
            evolution_names: list[str] = []
            if evolution_url and evolution_url.startswith("https://pokeapi.co/api/v2/"):
                evolution_response = await client.get(evolution_url)
                evolution_response.raise_for_status()
                chain = evolution_response.json().get("chain", {})

                def collect(node: dict) -> None:
                    name = node.get("species", {}).get("name")
                    if name:
                        evolution_names.append(name)
                    for next_node in node.get("evolves_to", []):
                        collect(next_node)

                collect(chain)
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=502, detail="PokéAPI request failed.") from exc

    payload = {
        "id": pokemon["id"],
        "name": pokemon["name"],
        "types": [entry["type"]["name"] for entry in pokemon.get("types", [])],
        "sprite": pokemon.get("sprites", {}).get("front_default"),
        "evolution_chain": evolution_names,
    }
    expires_at = now + timedelta(seconds=POKEMON_CACHE_TTL_SECONDS)
    if cached:
        cached.payload = json.dumps(payload)
        cached.expires_at = expires_at
    else:
        db.add(PokemonCache(cache_key=cache_key, payload=json.dumps(payload), expires_at=expires_at))
    db.commit()
    return payload


@app.post("/api/gamification/sleep-score")
def sleep_score(payload: SleepRequest):
    """Compute illustrative Drowsy Power; not a sleep or health target."""
    reward = calculate_drowsy_power(payload.sleep_minutes, payload.recent_sleep_minutes)
    return {"drowsy_power": reward.drowsy_power, "companion_xp": reward.companion_xp}


@app.post("/api/gamification/steps-reward")
def steps_reward(payload: StepsRequest):
    """Compute capped game items from steps; no milestone loss or clinical goal."""
    return activity_items_for_steps(payload.steps)


@app.post("/api/gamification/logging-reward")
def logging_reward(payload: LoggingRequest):
    """Reward logging cadence only, never glucose values or ranges."""
    return glucose_logging_reward(payload.consecutive_logging_days)


@app.post("/api/gamification/time-in-range")
def time_in_range(payload: RangeRequest):
    """Return informational percentage only; it has no effect on game rewards."""
    return {
        "time_in_range_percent": time_in_range_percentage(payload.readings_mg_dl),
        "reward_effect": "none",
        "note": "Informational only. The app does not set personal targets or provide medical advice.",
    }
