# backend/app/api/v1/

## Purpose
Endpoints under `/api/v1`.

## Contents
- `__init__.py`: package marker.
- `auth_routes.py`: register, login and `/auth/me`.
- `user_routes.py`: read and update the profile.
- `prediction_routes.py`: `POST /predict`, from photos to a saved plan, and `GET /predict/{id}`.
- `plan_routes.py`: read the plan, or make a new one from the profile without photos.
- `progress_routes.py`: add and list progress entries, with trends.
- `dev_routes.py`: photo analysis test endpoint. Not mounted in `main.py`.

## How it fits in
`frontend/src/pages/` calls these through `frontend/src/api/client.js`.

## Gotchas
- Each file has its own copy of the login check. Fix problems in all of them.
- `prediction_routes.py` and `plan_routes.py` each have fallbacks for missing models or failed AI
  requests.
