# backend/app/models/

## Purpose
SQLAlchemy tables.

## Contents
- `__init__.py`: imports all models, so Alembic sees them.
- `user.py`: `User`: login, body details and questionnaire answers.
- `body_analysis.py`: `BodyAnalysis`: the measurements from one scan.
- `transformation_plan.py`: `TransformationPlan`: targets and training strategy.
- `dietary_plan.py`: `DietaryPlan`: calories, macros and preferences.
- `timeline.py`: `Timeline`: phases and milestones.
- `models.py`: an older copy with its own `Base`. Nothing uses it.

## How it fits in
The `Progress` table is defined in `app/services/progress_service.py` instead.

## Gotchas
- A new model needs an import in `__init__.py`, a migration, and row level security.
