# backend/alembic/

## Purpose
Migrations for the database.

## Contents
- `env.py`: connects Alembic to the app's settings and models.
- `script.py.mako`: template for new migrations.
- `README`: the default Alembic note.
- `versions/`: the migrations.

## How it fits in
`alembic upgrade head` applies them.
