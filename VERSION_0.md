# Temple of TRANCE Multi-User Health App — Version 0

**Declaration date:** December 3, 2026  
**Status:** Declared development baseline  
**Project:** Temple of TRANCE Multi-User Health App

## Version 0 declaration

Temple of TRANCE Multi-User Health App Version 0 is the initial multi-user wellness application baseline. It establishes a user-friendly, mobile-accessible environment where each participant can have an individual account, maintain separate wellness records, complete health-oriented activities, and review personal progress.

Version 0 is intended as a private pilot and educational wellness platform. It is not an electronic medical record, emergency service, medical device, diagnostic system, or substitute for care from a qualified health professional.

## Version 0 scope

Version 0 includes:

- Individual user authentication
- User-isolated records
- Personal wellness dashboard
- Manual recording of weight, glucose, blood pressure, steps, and sleep
- Wellness activities and TRANCE XP
- Mobile-friendly interface
- Personal-data deletion controls
- Privacy and wellness safety notices
- GitHub-based source control and review
- ChatGPT Sites frontend architecture

## Multi-user data rule

Every stored record must be associated with the authenticated user's stable identifier. A visitor must never be able to select, retrieve, edit, or delete another user's private records.

## Deferred integrations

The following are intentionally outside the Version 0 baseline and will be introduced only after multi-user isolation is tested:

- Pokémon Fitbit Air authorization and synchronization
- Google Health or Fitbit API data
- PIRDDIIQ clinical-data exchange
- Automated clinical triage
- Coach or administrator population dashboards
- Production clinical deployment

## Version 0 acceptance criteria

Version 0 is ready for pilot testing when:

1. Multiple users can sign in independently.
2. Each user sees only their own records.
3. Health entries persist across sessions.
4. Unauthorized requests are rejected.
5. Users can remove their own Temple records.
6. The interface works on mobile and desktop screens.
7. The Site clearly displays its wellness and educational limitations.
8. No wearable or clinical token is shared between users.

## Planned hosting model

- **GitHub:** source code, documentation, branches, and pull requests
- **ChatGPT Sites:** multi-user frontend, hosted identity, and user-facing dashboard
- **Sites D1:** structured user-owned wellness records
- **Replit:** future protected integration services
- **Fitbit Air:** future user-authorized wearable connection

This declaration establishes Version 0 as the reference baseline for subsequent Temple of TRANCE releases.
