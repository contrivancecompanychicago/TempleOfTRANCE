## Demo mode and safety

`USE_MOCK_DATA=true` is the local development default. It provides fictional scenario data and simulator endpoints without OAuth or wearable credentials. Available scenarios: `rested-active`, `logging-streak`, and `recovery-day`. The dashboard has a Demo Mode toggle and simulator drawer for changing scenarios, syncing sample sleep, adding 2,000 steps, and adding a logging day.

This mode is for software testing, not patient care. Values are synthetic and are not an asserted Google Health API schema. Time-in-range is informational and does not influence game rewards. Logging consistency alone can unlock game encounters; no glucose value/range is used to calculate XP or rewards. Out-of-range sample values never cause a penalty.

The `?mock=true` query parameter can request sample health payloads on `/api/health/sleep`, `/api/health/steps-list`, and `/api/health/blood-glucose`, even when the global mock flag is off. Simulator state endpoints require mock mode or the same query flag. OAuth routes return a demo status while mock mode is active.

No “Google Health API v4” or `health.*` scope is assumed to exist. Verify the wearable, current provider API, scopes, and data types before enabling a real connector. The browser session ID and local SQLite are not production authentication/storage for health data.
