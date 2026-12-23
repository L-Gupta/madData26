# backend/app/core/

## Purpose
Shared foundations.

## Contents
- `__init__.py`: package marker.
- `config.py`: `settings` from `backend/.env`. Refuses to start in production with an unsafe login
  secret or SQLite.
- `database.py`: engine, `SessionLocal`, `Base` and `get_db`.
- `security.py`: password hashing, and creating and checking login tokens.

## How it fits in
Used everywhere in `app/`.

## Gotchas
- Without `DATABASE_URL` it uses the SQLite file `backend/physique.db`.
