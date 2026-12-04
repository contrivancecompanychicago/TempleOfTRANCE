# Temple of TRANCE wellness monorepo starter

This branch now includes an experimental React + FastAPI workspace under `frontend/` and `backend/`. The existing root application and the earlier `python_backend/` prototype are left intact; use the new workspace as the requested Vite/TypeScript scaffold.

## Important health API limitation

This project does **not** assume that a generally available “Google Health API v4” or the requested `health.sleep.read`, `health.activity.read`, and `health.blood_glucose.read` scopes exist. Google Health Connect is primarily an Android on-device platform and is not the same as a server-side Google API. Verify the wearable product, API, supported data types, and OAuth scopes with the vendor before enabling ingestion. OAuth scopes here are configurable placeholders. The health-data endpoint intentionally returns `501 Not Implemented` until a real provider adapter is added.

## Run backend locally

```bash
cd backend
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set SESSION_SECRET, TOKEN_ENCRYPTION_KEY, Google OAuth client values, and CORS_ORIGINS.
uvicorn main:app --reload
```

Generate values:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(48))'
python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

## Run frontend locally

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Set `VITE_API_BASE_URL` to the backend origin (default `http://localhost:8000`). CORS is restricted to the configured origins. For local dev, `http://localhost:5173` is the default backend allowlist.

## Included routes and demo behavior

- `GET /health` — liveness check.
- `GET /auth/login` and `GET /auth/callback` — OAuth scaffold with signed state; credentials are encrypted before SQLite persistence.
- `GET /api/health/{data_type}` — reserved adapter route; returns `501` until provider details are verified and implemented.
- `GET /api/pokemon/{identifier}` — server-side PokéAPI v2 lookup, with SQLite response caching, including sprite, types, and evolution chain.
- `POST /api/gamification/sleep-score`, `/steps-reward`, `/logging-reward`, `/time-in-range` — illustrative, non-clinical demo calculations.

The frontend dashboard is a prototype and shows clearly labeled sample wellness values. It does not collect actual health readings or connect to a wearable yet.

## Safety and privacy

- No dosing calculations, clinical alerts, diagnosis, or treatment recommendations.
- Out-of-range readings are never penalized. Time-in-range is informational and does not affect encounters or rewards.
- Do not use game scores as health targets or advice.
- OAuth scopes are placeholders. Do not deploy or request consent with them until the real provider confirms them.
- This local prototype's browser session ID is not a user identity system. Add reviewed authentication, authorization, consent, audit, retention, and key management before handling real patient data.
- Keep secrets out of source control. Use HTTPS and secure cookies in deployment.
- Pokémon artwork and related branding may require separate rights review.

`backend/nightscout_client.py` is an optional integration boundary and remains disabled until configured with a verified deployment and reviewed security model. Do not expose it as a public proxy.
