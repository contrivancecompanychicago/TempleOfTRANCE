# Temple of TRANCE — Python wellness prototype

An isolated Python 3.12+ starter backend for a motivational wellness companion. It is intentionally separate from the repository's existing Node.js application.

## Important provider limitation

This scaffold does **not** pretend that a public “Google Health API v4” or the scopes `health.sleep.read`, `health.activity.read`, and `health.blood_glucose.read` are established Google APIs. Google Health Connect is an Android on-device platform; Google Fit APIs are a different product and are being phased out. Verify the actual wearable, platform, API, supported data types, and OAuth scopes with the device/provider before enabling integration.

The OAuth routes use the requested scopes as configurable placeholders. The health data adapter deliberately returns HTTP 501 until a verified provider-specific API implementation is supplied. Do not ship with placeholder scopes or an unverified API.

## Run locally

```bash
cd python_backend
python3.12 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Set real OAuth client values, a strong SESSION_SECRET, and a Fernet key.
uvicorn app.main:app --reload
```

Generate secrets, for example:

```bash
python -c 'import secrets; print(secrets.token_urlsafe(48))'
python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())'
```

Configure the Google OAuth consent screen and a redirect URI that exactly matches `GOOGLE_REDIRECT_URI`. OAuth scopes in `.env.example` are placeholders and may be rejected by Google. `COOKIE_HTTPS_ONLY=true` should be used behind HTTPS; set it to `false` only for local HTTP development.

## Endpoints

- `GET /health` — liveness check.
- `GET /auth/login` — start Google OAuth; stores a signed OAuth state in the session.
- `GET /auth/callback` — validate state, exchange the code, and encrypt credentials at rest in local SQLite.
- `POST /api/gamification/sleep-score` — calculate a non-clinical game score from supplied sleep durations.
- `POST /api/gamification/steps-reward` — calculate capped game items from steps.
- `POST /api/gamification/logging-reward` — calculate an encounter reward from consecutive logging days.
- `POST /api/gamification/time-in-range` — calculate an informational percentage only; it is **never** used for rewards.
- `GET /api/health/{data_type}` — documented provider adapter placeholder; returns 501 until a verified API is implemented.

The initial local session is a browser session identifier, **not an account or identity system**. Do not expose this prototype to the public internet or use it for real patient data before adding proper authentication, authorization, consent, audit, retention, and deployment security.

## Safety and data handling

- No dosing calculations, clinical alerts, diagnosis, or treatment recommendations.
- Out-of-range readings never reduce rewards or trigger penalties.
- In-range percentage is informational and does not influence encounters; this avoids incentivizing users to alter, omit, or cherry-pick readings.
- Do not use game scores as health targets. Sleep/activity scoring is illustrative and not medical guidance.
- OAuth credentials are encrypted with `TOKEN_ENCRYPTION_KEY`; losing this key makes stored credentials unreadable. Keep keys out of source control and use a managed secrets/key service for deployment.
- SQLite is for local prototyping only. Use a reviewed, encrypted production storage design before handling health data.
- Pokémon names, characters, and artwork may have separate rights. Review usage and licensing before release.

## Project layout

```text
python_backend/
├── .env.example
├── README.md
├── requirements.txt
└── app/
    ├── __init__.py
    ├── gamification.py
    ├── health_client.py
    └── main.py
```

See `app/health_client.py` for the provider boundary and the exact missing integration point.
