# backend/

## Purpose
FastAPI service: accounts, photo analysis, predictions and plans.

## Contents
- `app/`: the application.
- `alembic/`: database migrations.
- `alembic.ini`: Alembic settings. The database address comes from the app, not from here.
- `requirements.txt`: pinned dependencies.
- `Dockerfile`: production image. Applies migrations each time it starts.
- `.env.example`: variables to copy to `.env`.
- `.dockerignore`: files left out of the image.
- `.gitignore`: ignores the virtual environment.

## How it fits in
Run everything from this folder. Imports are `app.*`.
