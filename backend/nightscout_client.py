"""Optional Nightscout connector boundary.

Disabled by default. Implement and review this adapter for a specific Nightscout
instance before use. Never expose a general-purpose URL proxy or put an API
secret in browser code. Returned SGVs are user health data and need consent,
access controls, encryption, and a retention policy.
"""

from __future__ import annotations


class NightscoutNotConfigured(RuntimeError):
    """Raised until an explicitly configured provider adapter is implemented."""


def fetch_sgvs(*, base_url: str, api_secret: str) -> list[dict]:
    """Reserved interface for an opt-in Nightscout SGV adapter.

    ``python-nightscout`` integration is intentionally not assumed to be a
    standardized package/API. Confirm the user's Nightscout version and auth
    mechanism, then implement this function using its current documentation.
    """
    del base_url, api_secret
    raise NightscoutNotConfigured(
        "Nightscout is disabled until a verified, secure adapter is configured."
    )
