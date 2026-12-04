"""Google OAuth helpers and an explicit health-provider adapter boundary.

The requested “Google Health API v4” and health.* scopes must be verified with
Google/the wearable vendor before integration. This module does not invent API
resources or claim that a service called ``googlehealth v4`` exists. OAuth token
exchange can be scaffolded, but fetching health records intentionally raises
:class:`HealthProviderNotConfigured` until a documented provider API is wired in.
"""

from __future__ import annotations

import os
from typing import Any

from google_auth_oauthlib.flow import Flow

PLACEHOLDER_SCOPES = (
    "health.sleep.read",
    "health.activity.read",
    "health.blood_glucose.read",
)
SUPPORTED_DATA_TYPES = {"sleep", "steps-list", "blood-glucose"}


class HealthProviderNotConfigured(RuntimeError):
    """Raised until a real, documented Google/device data API is configured."""


def configured_scopes() -> list[str]:
    """Read OAuth scopes from the environment, defaulting to requested placeholders."""
    raw = os.getenv("GOOGLE_HEALTH_SCOPES", ",".join(PLACEHOLDER_SCOPES))
    return [scope.strip() for scope in raw.split(",") if scope.strip()]


def oauth_flow(state: str | None = None) -> Flow:
    """Create a Google OAuth flow using environment-configured client credentials."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not client_id or not client_secret or not redirect_uri:
        raise ValueError("Google OAuth client ID, secret, and redirect URI are required.")

    flow = Flow.from_client_config(
        {
            "web": {
                "client_id": client_id,
                "client_secret": client_secret,
                "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                "token_uri": "https://oauth2.googleapis.com/token",
                "redirect_uris": [redirect_uri],
            }
        },
        scopes=configured_scopes(),
        state=state,
    )
    flow.redirect_uri = redirect_uri
    return flow


def fetch_health_data(
    credentials: Any,
    data_type: str,
    start_time: str | None = None,
    end_time: str | None = None,
) -> dict[str, Any]:
    """Placeholder for a verified provider-specific API adapter.

    ``google-api-python-client`` is included for a future documented Google API
    discovery service. No reliable API name/version/resource method is assumed
    here: those details must come from the provider's current documentation.
    """
    del credentials, start_time, end_time
    if data_type not in SUPPORTED_DATA_TYPES:
        raise ValueError(f"Unsupported data type: {data_type}")
    raise HealthProviderNotConfigured(
        "Health record reads are not implemented: verify the wearable provider's "
        "current API, OAuth scopes, endpoint, and supported data types first."
    )
