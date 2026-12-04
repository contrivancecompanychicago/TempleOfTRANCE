"""Deterministic, fictional wellness samples for local demo mode.

These payloads are realistic-shaped examples, not real patient data and not a
claim about an actual Google Health API v4 schema. The provider/API/scopes must
be verified before production ingestion. Never use sample glucose values for
clinical decisions or to determine rewards.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

SCENARIOS: dict[str, dict[str, Any]] = {
    "rested-active": {
        "label": "Rested & Active Day",
        "sleep_minutes": 465,
        "recent_sleep_minutes": [450, 470, 455, 465, 480, 460, 465],
        "steps": 8_420,
        "logging_days": 2,
        "glucose_readings_mg_dl": [112, 145, 98, 167],
    },
    "logging-streak": {
        "label": "Consistent Logging Week",
        "sleep_minutes": 420,
        "recent_sleep_minutes": [420, 435, 410, 425, 415, 430, 420],
        "steps": 5_120,
        "logging_days": 7,
        "glucose_readings_mg_dl": [105, 184, 132, 68, 151],
    },
    "recovery-day": {
        "label": "Low Activity / Recovery Day",
        "sleep_minutes": 390,
        "recent_sleep_minutes": [390, 430, 410, 370, 420, 400, 390],
        "steps": 1_180,
        "logging_days": 1,
        "glucose_readings_mg_dl": [119, 205, 87],
    },
}


def scenario_payload(name: str) -> dict[str, Any]:
    """Return a defensive copy of a known demo scenario."""
    if name not in SCENARIOS:
        raise ValueError(f"Unknown scenario. Choose one of: {', '.join(SCENARIOS)}")
    return {**SCENARIOS[name], "glucose_readings_mg_dl": list(SCENARIOS[name]["glucose_readings_mg_dl"]),
            "recent_sleep_minutes": list(SCENARIOS[name]["recent_sleep_minutes"])}


def sample_health_payload(data_type: str, scenario: dict[str, Any]) -> dict[str, Any]:
    """Build illustrative sample records by requested type.

    This is Google-Fit/health-shaped sample content only; the precise provider
    schema is intentionally not asserted because the requested API is unverified.
    """
    now = datetime.now(timezone.utc)
    if data_type == "sleep":
        minutes = int(scenario["sleep_minutes"])
        end = now.replace(hour=7, minute=0, second=0, microsecond=0)
        start = end - timedelta(minutes=minutes)
        return {"demo": True, "data_type": "sleep", "sessions": [{
            "startTime": start.isoformat(), "endTime": end.isoformat(),
            "durationMinutes": minutes, "source": "Temple demo generator",
        }]}
    if data_type == "steps-list":
        return {"demo": True, "data_type": "steps-list", "steps": [{
            "date": now.date().isoformat(), "count": int(scenario["steps"]),
            "unit": "count", "source": "Temple demo generator",
        }]}
    if data_type == "blood-glucose":
        return {"demo": True, "data_type": "blood-glucose", "readings": [
            {"timestamp": (now - timedelta(hours=index * 4)).isoformat(),
             "value": float(value), "unit": "mg/dL", "source": "Temple demo generator"}
            for index, value in enumerate(scenario["glucose_readings_mg_dl"])
        ]}
    raise ValueError("Unsupported demo data type.")
