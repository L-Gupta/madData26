# backend/app/

## Purpose
The application.

## Contents
- `__init__.py`: package marker.
- `main.py`: creates the app and CORS, and mounts the routers under `/api/v1`.
- `api/`: endpoints.
- `core/`: settings, database and login.
- `models/`: database tables.
- `schemas/`: Pydantic models, mostly unused.
- `services/`: photo analysis, plan creation and storage.
- `agents/`: Gemini prompts for the plans.
- `ML/`: prediction models and their training.
- `workers/`: an unused start on background jobs.

## How it fits in
Main flow, in `api/v1/prediction_routes.py`: `services/cv_service.py` measures the photos, `ML/`
predicts, `agents/` write the plan, `services/` save it.
