"""OAuth scaffolding and provider adapter boundary for health data.

The requested Google Health API v4 and health.* scopes must be verified with
Google and the wearable vendor. This module deliberately does not invent an
API discovery service or endpoint. Fetching health records stays disabled until
an actual documented provider API has been selected and reviewed.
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
    """Raised while no verified health-data API adapter is configured."""


def configured_scopes() -> list[str]:
    """Read comma-separated OAuth scopes, defaulting to unverified placeholders."""
    raw = os.getenv("GOOGLE_HEALTH_SCOPES", ",".join(PLACEHOLDER_SCOPES))
    return [scope.strip() for scope in raw.split(",") if scope.strip()]


def oauth_flow(state: str | None = None) -> Flow:
    """Build OAuth flow from environment-provided credentials and redirect URI."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")
    redirect_uri = os.getenv("GOOGLE_REDIRECT_URI")
    if not all((client_id, client_secret, redirect_uri)):
        raise ValueError("Google OAuth client ID, secret, and redirect URI are required.")
    flow = Flow.from_client_config(
        {"web": {
            "client_id": client_id,
            "client_secret": client_secret,
            "auth_uri": "https://accounts.google.com/o/oauth2/auth",
            "token_uri": "https://oauth2.googleapis.com/token",
            "redirect_uris": [redirect_uri],
        }},
        scopes=configured_scopes(),
        state=state,
    )
    flow.redirect_uri = redirect_uri
    return flow


def fetch_health_data(credentials: Any, data_type: str) -> dict[str, Any]:
    """Provider-specific read placeholder for sleep, steps, or blood glucose.

    ``google-api-python-client`` remains available for a future confirmed Google
    discovery API. The service name, version, resource methods, scopes, and data
    types must first be verified against current provider documentation.
    """
    del credentials
    if data_type not in SUPPORTED_DATA_TYPES:
        raise ValueError(f"Unsupported data type: {data_type}")
    raise HealthProviderNotConfigured(
        "Health data is not connected: verify the wearable provider API, scopes, "
        "endpoint, and data types before enabling this adapter."
    )
