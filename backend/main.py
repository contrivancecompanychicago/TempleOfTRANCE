"""FastAPI starter API with opt-in mock wellness and game simulation routes.

Demo values are fictional, educational examples—not health records, API schema
claims, diagnoses, clinical alerts, or medical advice. Mock mode is enabled by
default for local development. Do not deploy the demo session identity or SQLite
storage as a production patient-data system.
"""

from __future__ import annotations

import json
import os
import secrets
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Generator, Literal

import httpx
from cryptography.fernet import Fernet, InvalidToken
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from pydantic import BaseModel, Field
from sqlalchemy import DateTime, Integer, LargeBinary, String, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker
from starlette.middleware.sessions import SessionMiddleware

from gamification import activity_items_for_steps, calculate_drowsy_power, glucose_logging_reward, time_in_range_percentage
from health_client import HealthProviderNotConfigured, fetch_health_data, oauth_flow
from mock_data import SCENARIOS, sample_health_payload, scenario_payload

load_dotenv()
USE_MOCK_DATA = os.getenv("USE_MOCK_DATA", "true").lower() in {"1", "true", "yes", "on"}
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
    """Encrypted provider credentials indexed by a local demo session key."""
    __tablename__ = "oauth_credentials"
    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    encrypted_json: Mapped[bytes] = mapped_column(LargeBinary, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class PokemonCache(Base):
    """Cached PokéAPI metadata response."""
    __tablename__ = "pokemon_cache"
    cache_key: Mapped[str] = mapped_column(String(128), primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class DemoState(Base):
    """Per-browser-session state for mock scenarios and game interactions."""
    __tablename__ = "demo_state"
    owner_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    scenario: Mapped[str] = mapped_column(String(48), default="rested-active")
    sleep_minutes: Mapped[int] = mapped_column(Integer, default=465)
    steps: Mapped[int] = mapped_column(Integer, default=8420)
    logging_days: Mapped[int] = mapped_column(Integer, default=2)
    level: Mapped[int] = mapped_column(Integer, default=5)
    xp: Mapped[int] = mapped_column(Integer, default=0)
    berries: Mapped[int] = mapped_column(Integer, default=3)
    candy: Mapped[int] = mapped_column(Integer, default=2)
    pokemon_id: Mapped[int] = mapped_column(Integer, default=25)
    encounters: Mapped[str] = mapped_column(Text, default='["pikachu"]')
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Create local prototype database tables."""
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="Temple of TRANCE API", version="0.2.0", lifespan=lifespan)
origins = [item.strip() for item in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if item.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True,
                   allow_methods=["GET", "POST", "OPTIONS"], allow_headers=["Authorization", "Content-Type"])
# A fixed local-only fallback makes mock mode usable without secrets. Never rely
# on this fallback outside a local demo; production must provide a strong secret.
if SESSION_SECRET or USE_MOCK_DATA:
    app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET or "local-demo-only-change-before-deploy",
                       https_only=os.getenv("COOKIE_HTTPS_ONLY", "false" if USE_MOCK_DATA else "true").lower() == "true",
                       same_site="lax", session_cookie="temple_session")


def get_db() -> Generator[Session, None, None]:
    """Yield and close one database session per request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_owner_id(request: Request) -> str:
    """Return a local browser-session key (not a verified user identity)."""
    try:
        owner = request.session.get("owner_id")
        if not owner:
            owner = secrets.token_urlsafe(24)
            request.session["owner_id"] = owner
        return owner
    except AssertionError as exc:
        raise HTTPException(status_code=503, detail="Configure SESSION_SECRET to enable sessions.") from exc


def mock_requested(request: Request) -> bool:
    """Use mock payloads when globally enabled or explicitly requested by query."""
    return USE_MOCK_DATA or request.query_params.get("mock", "").lower() in {"1", "true", "yes"}


def get_demo_state(owner: str, db: Session) -> DemoState:
    """Return/create a browser-session-scoped demo state row."""
    state = db.get(DemoState, owner)
    if state is None:
        initial = scenario_payload("rested-active")
        state = DemoState(owner_id=owner, scenario="rested-active", sleep_minutes=initial["sleep_minutes"],
                          steps=initial["steps"], logging_days=initial["logging_days"])
        db.add(state)
        db.commit()
        db.refresh(state)
    return state


def state_response(state: DemoState) -> dict:
    """Serialize demo state and computed non-clinical rewards."""
    reward = calculate_drowsy_power(state.sleep_minutes, scenario_payload(state.scenario)["recent_sleep_minutes"])
    items = activity_items_for_steps(state.steps)
    return {"demo": True, "scenario": state.scenario, "scenario_label": SCENARIOS[state.scenario]["label"],
            "sleep_minutes": state.sleep_minutes, "sleep_hours": round(state.sleep_minutes / 60, 1),
            "drowsy_power": reward.drowsy_power, "steps": state.steps, "step_milestone": 7500,
            "logging_days": state.logging_days, "level": state.level, "xp": state.xp,
            "berries": state.berries + items["berries"], "candy": state.candy + items["candy"],
            "pokemon_id": state.pokemon_id, "evolution_progress": min(100, state.xp % 100),
            "encounters": json.loads(state.encounters)}


def require_demo(request: Request) -> None:
    """Require global demo mode or explicit ``?mock=true`` for simulator routes."""
    if not mock_requested(request):
        raise HTTPException(status_code=403, detail="Demo controls are disabled. Enable USE_MOCK_DATA or pass mock=true.")


def get_fernet() -> Fernet:
    """Load encryption key and fail closed before storing provider credentials."""
    if not TOKEN_ENCRYPTION_KEY:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is not configured.")
    try:
        return Fernet(TOKEN_ENCRYPTION_KEY.encode("ascii"))
    except (ValueError, UnicodeEncodeError) as exc:
        raise HTTPException(status_code=503, detail="TOKEN_ENCRYPTION_KEY is invalid.") from exc


def credentials_for(owner: str, db: Session, fernet: Fernet):
    """Decrypt authorized-user credentials from local SQLite."""
    row = db.get(OAuthCredential, owner)
    if row is None:
        raise HTTPException(status_code=401, detail="Connect a provider account first.")
    from google.oauth2.credentials import Credentials
    try:
        credentials = Credentials.from_authorized_user_info(json.loads(fernet.decrypt(row.encrypted_json).decode()))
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


class ScenarioRequest(BaseModel):
    scenario: Literal["rested-active", "logging-streak", "recovery-day"]


class SimulateRequest(BaseModel):
    action: Literal["sync-sleep", "add-steps", "log-glucose"]
    amount: int | None = Field(default=None, ge=0, le=100_000)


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
def health() -> dict:
    """Liveness and public demo-mode status."""
    return {"status": "ok", "use_mock_data": USE_MOCK_DATA}


@app.get("/api/config")
def config() -> dict:
    """Frontend-safe mode flags; includes no client secrets."""
    return {"use_mock_data": USE_MOCK_DATA, "health_provider_ready": False}


@app.get("/auth/login")
def auth_login(request: Request):
    """Start real-provider OAuth only when mock mode is disabled."""
    if mock_requested(request):
        return JSONResponse({"demo": True, "status": "running_in_demo_mode", "message": "OAuth is bypassed in demo mode."})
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
    """Validate state and store encrypted OAuth credentials; unavailable in mock mode."""
    if mock_requested(request):
        return {"demo": True, "status": "running_in_demo_mode", "health_data_enabled": False}
    expected, returned = request.session.get("oauth_state"), request.query_params.get("state", "")
    if not expected or not returned or not secrets.compare_digest(expected, returned):
        raise HTTPException(status_code=400, detail="OAuth state validation failed.")
    if request.query_params.get("error"):
        request.session.pop("oauth_state", None)
        raise HTTPException(status_code=400, detail="Provider authorization was not completed.")
    try:
        flow = oauth_flow(state=expected)
        flow.fetch_token(authorization_response=str(request.url))
        encrypted = get_fernet().encrypt(flow.credentials.to_json().encode())
        owner = get_owner_id(request)
        row = db.get(OAuthCredential, owner)
        if row is None:
            row = OAuthCredential(owner_id=owner, encrypted_json=encrypted, updated_at=datetime.now(timezone.utc))
            db.add(row)
        else:
            row.encrypted_json, row.updated_at = encrypted, datetime.now(timezone.utc)
        db.commit()
    except HTTPException:
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=502, detail="OAuth callback could not be completed.") from exc
    finally:
        request.session.pop("oauth_state", None)
    return {"status": "connected", "health_data_enabled": False,
            "message": "The health provider adapter must be verified before data access."}


@app.get("/api/health/{data_type}")
def read_health_data(data_type: Literal["sleep", "steps-list", "blood-glucose"], request: Request,
                     db: Session = Depends(get_db)):
    """Return fictional sample records in mock mode; otherwise disabled adapter."""
    if mock_requested(request):
        state = get_demo_state(get_owner_id(request), db)
        scenario = scenario_payload(state.scenario)
        scenario.update({"sleep_minutes": state.sleep_minutes, "steps": state.steps,
                         "logging_days": state.logging_days})
        return sample_health_payload(data_type, scenario)
    try:
        return fetch_health_data(credentials_for(get_owner_id(request), db, get_fernet()), data_type)
    except HealthProviderNotConfigured as exc:
        raise HTTPException(status_code=501, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/demo/state")
def demo_state(request: Request, db: Session = Depends(get_db)):
    """Get current local simulator state."""
    require_demo(request)
    return state_response(get_demo_state(get_owner_id(request), db))


@app.post("/api/demo/scenario")
def set_scenario(payload: ScenarioRequest, request: Request, db: Session = Depends(get_db)):
    """Load one preset scenario and initialize game resources."""
    require_demo(request)
    owner = get_owner_id(request)
    state = get_demo_state(owner, db)
    values = scenario_payload(payload.scenario)
    state.scenario, state.sleep_minutes, state.steps, state.logging_days = (
        payload.scenario, values["sleep_minutes"], values["steps"], values["logging_days"])
    state.xp = max(state.xp, values["sleep_minutes"] // 30)
    state.level = max(1, 1 + state.xp // 100)
    state.updated_at = datetime.now(timezone.utc)
    db.commit()
    return state_response(state)


@app.post("/api/demo/simulate")
def simulate(payload: SimulateRequest, request: Request, db: Session = Depends(get_db)):
    """Apply a safe, fictional sleep/steps/logging event to the demo companion."""
    require_demo(request)
    state = get_demo_state(get_owner_id(request), db)
    if payload.action == "sync-sleep":
        state.sleep_minutes = payload.amount if payload.amount is not None else 480
        state.xp += calculate_drowsy_power(state.sleep_minutes, scenario_payload(state.scenario)["recent_sleep_minutes"]).companion_xp
    elif payload.action == "add-steps":
        state.steps += payload.amount if payload.amount is not None else 2_000
        state.berries += max(0, state.steps // 2_500)
        state.candy += max(0, state.steps // 5_000)
        state.xp += 20
    else:
        state.logging_days += 1
        reward = glucose_logging_reward(state.logging_days)
        if reward["rare_encounter"]:
            encounters = json.loads(state.encounters)
            encounters.append("eevee" if "eevee" not in encounters else "snorlax")
            state.encounters = json.dumps(encounters)
        # Glucose values/TIR never affect XP, encounters, or resources.
        state.xp += 10
    state.level = max(1, 1 + state.xp // 100)
    state.updated_at = datetime.now(timezone.utc)
    db.commit()
    return state_response(state)


@app.post("/api/demo/evolve")
def evolve(request: Request, db: Session = Depends(get_db)):
    """Spend demo candy to evolve Pikachu into Raichu as a game-only mechanic."""
    require_demo(request)
    state = get_demo_state(get_owner_id(request), db)
    if state.pokemon_id != 25:
        raise HTTPException(status_code=409, detail="This demo partner has already evolved.")
    if state.candy < 3:
        raise HTTPException(status_code=409, detail="Earn 3 Candy in demo mode to evolve.")
    state.candy -= 3
    state.pokemon_id = 26
    state.xp += 25
    state.level = max(1, 1 + state.xp // 100)
    state.updated_at = datetime.now(timezone.utc)
    db.commit()
    return state_response(state)


@app.get("/api/pokemon/{identifier}")
async def get_pokemon(identifier: str, db: Session = Depends(get_db)):
    """Fetch/cache sprite, types, and evolution names from PokéAPI v2."""
    key = identifier.strip().lower()
    if not key or len(key) > 80 or not all(char.isalnum() or char == "-" for char in key):
        raise HTTPException(status_code=400, detail="Invalid Pokémon identifier.")
    cache_key = f"pokemon:{key}"
    cached = db.get(PokemonCache, cache_key)
    now = datetime.now(timezone.utc)
    if cached:
        expires = cached.expires_at.replace(tzinfo=timezone.utc) if cached.expires_at.tzinfo is None else cached.expires_at
        if expires > now:
            return json.loads(cached.payload)
    try:
        async with httpx.AsyncClient(timeout=8.0, follow_redirects=False) as client:
            response = await client.get(f"{POKEAPI_BASE_URL}/pokemon/{key}")
            if response.status_code == 404:
                raise HTTPException(status_code=404, detail="Pokémon not found.")
            response.raise_for_status()
            pokemon = response.json()
            species_url = pokemon.get("species", {}).get("url", "")
            if not species_url.startswith("https://pokeapi.co/api/v2/"):
                raise HTTPException(status_code=502, detail="PokéAPI species URL was invalid.")
            species_response = await client.get(species_url)
            species_response.raise_for_status()
            species = species_response.json()
            evolution_names: list[str] = []
            evolution_url = species.get("evolution_chain", {}).get("url", "")
            if evolution_url.startswith("https://pokeapi.co/api/v2/"):
                evolution_response = await client.get(evolution_url)
                evolution_response.raise_for_status()
                def collect(node: dict) -> None:
                    name = node.get("species", {}).get("name")
                    if name:
                        evolution_names.append(name)
                    for child in node.get("evolves_to", []):
                        collect(child)
                collect(evolution_response.json().get("chain", {}))
    except HTTPException:
        raise
    except (httpx.HTTPError, ValueError, KeyError) as exc:
        raise HTTPException(status_code=502, detail="PokéAPI request failed.") from exc
    payload = {"id": pokemon["id"], "name": pokemon["name"],
               "types": [entry["type"]["name"] for entry in pokemon.get("types", [])],
               "sprite": pokemon.get("sprites", {}).get("front_default"),
               "evolution_chain": evolution_names}
    expires = now + timedelta(seconds=POKEMON_CACHE_TTL_SECONDS)
    if cached:
        cached.payload, cached.expires_at = json.dumps(payload), expires
    else:
        db.add(PokemonCache(cache_key=cache_key, payload=json.dumps(payload), expires_at=expires))
    db.commit()
    return payload


@app.post("/api/gamification/sleep-score")
def sleep_score(payload: SleepRequest):
    """Compute game-only sleep companion score."""
    result = calculate_drowsy_power(payload.sleep_minutes, payload.recent_sleep_minutes)
    return {"drowsy_power": result.drowsy_power, "companion_xp": result.companion_xp}


@app.post("/api/gamification/steps-reward")
def steps_reward(payload: StepsRequest):
    """Compute capped sample activity items."""
    return activity_items_for_steps(payload.steps)


@app.post("/api/gamification/logging-reward")
def logging_reward(payload: LoggingRequest):
    """Reward logging cadence only; readings are never accepted here."""
    return glucose_logging_reward(payload.consecutive_logging_days)


@app.post("/api/gamification/time-in-range")
def time_in_range(payload: RangeRequest):
    """Informational percentage; explicitly has no effect on game rewards."""
    return {"time_in_range_percent": time_in_range_percentage(payload.readings_mg_dl),
            "reward_effect": "none", "note": "Informational demo only; not a personal target or medical advice."}
