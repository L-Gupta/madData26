# backend/alembic/versions/

## Purpose
Migrations in order.

## Contents
- `0001_baseline.py`: users, body analysis, and the three plan tables.
- `0002_enable_rls.py`: turns on row level security for those tables on Supabase.

## Gotchas
- The `progress` table is not here. `app/services/progress_service.py` creates it. See
  `THREATS.md`.
