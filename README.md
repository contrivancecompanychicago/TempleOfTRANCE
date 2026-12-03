# Temple of TRANCE Health App

A mobile-friendly, multi-user wellness application for recording personal health measurements, completing gamified wellness activities, and preparing for individual Fitbit Air connections.

## Multi-user foundation

- Firebase email/password authentication
- Firebase Admin ID-token verification on every private API route
- Firestore records stored below `temple_users/{uid}`
- User-scoped health metrics and workout sessions
- Personal dashboard and TRANCE XP
- Data deletion control
- Fitbit Air placeholder for Stage 2 OAuth integration

No user ID is accepted from the browser for private operations. The backend derives the owner from the verified Firebase token, preventing one signed-in user from selecting another user's records.

## Replit setup

1. Import this repository into Replit.
2. Create or select a Firebase project.
3. Enable **Authentication → Sign-in method → Email/Password**.
4. Create a Firestore database and deploy `firestore.rules`.
5. Create a Firebase Web App and copy its public configuration values.
6. Create a Firebase service account for the server.
7. Add every variable from `.env.example` to **Replit Secrets**. Paste the service-account JSON as one line into `FIREBASE_SERVICE_ACCOUNT_JSON`.
8. Run:

```bash
npm install
npm start
```

The application listens on `PORT` or port `8080`.

## API

Public:

- `GET /api/v1/health`
- `GET /api/v1/config`

Authenticated with `Authorization: Bearer <Firebase ID token>`:

- `GET /api/v1/dashboard`
- `GET /api/v1/workouts`
- `POST /api/v1/metrics`
- `POST /api/v1/sessions`
- `DELETE /api/v1/me/data`

## Fitbit Air next stage

Stage 2 should add Fitbit OAuth authorization per signed-in user. Refresh tokens must be encrypted on the server and associated with the verified Firebase UID. Do not share a Fitbit authorization or token among Temple users.

## Safety

Temple of TRANCE is a wellness and educational tool. It is not an emergency service, medical device, diagnosis system, or replacement for a qualified clinician.
