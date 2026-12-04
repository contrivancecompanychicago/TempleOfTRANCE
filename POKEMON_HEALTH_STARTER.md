# Temple of TRANCE — Pokémon Health Prototype

This branch provides a safe starter scaffold for a wellness game that uses Pokémon as motivational companions and supports future Fitbit/Google Health connections.

## Safety

- This app is educational and does not provide medical diagnosis or treatment advice.
- Game rewards must not depend on a glucose value or encourage unsafe activity.
- Do not enter this app's records and do not send health measurements to PokeAPI.
- Fitbit tokens and refresh secrets must remain encrypted and server-side.

## Pokémon provider

PokeAPI is the public Pokémon data source. The browser calls only Temple API routes; the server should proxy PokeAPI or cache approved Pokémon metadata.

Prototype endpoint:

```text
GET /api/v1/pokemon/encounter
```

The endpoint will return display metadata such as name, types, and official sprite URL. Never scrape or store Pokémon artwork outside a license and usage review.

## Suggested first implementation

1. Add a user collection named `pokemon_collection` below `temple_users/{uid}`.
2. Add a user collection named `encounter_events` below `temple_users/{uid}`.
3. Reward users for a verified activity or workout event, not for glucose readings.
4. Add a server-side PokeAPI cache with a short timeout and fallback behavior.
5. Add a Fitbit connection record with `status`, `connectedAt`, and a redacted provider identifier.
6. Keep OAuth access and refresh tokens outside Firestore or encrypt them using a managed secret system.
7. Add explicit consent and disconnect controls before wearable integration.

## API shape

```json
{
  "apiVersion": "v1",
  "pokemon": {
    "dex": 25,
    "name": "pikachu",
    "types": ["electric"],
    "sprite": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png"
  }
}
```

## Non-medical reward example

A completed user-selected walk or Temple workout can award one encounter chance. The game should show a disclosure that activity does not replace diabetes care or clinician guidance.
