# backend/app/services/

## Purpose
Photo analysis, and saving results.

## Contents
- `__init__.py`: package marker.
- `cv_service.py`: `CVService`: finds the body with MediaPipe, checks the photo, and measures
  proportions relative to height.
- `ai_agent.py`: runs the training, diet and timeline steps in order.
- `planner_service.py`: runs those steps and saves the result.
- `plan_service.py`: saves and loads the three plans.
- `prediction_service.py`: saves and loads a body analysis.
- `progress_service.py`: the `Progress` table, its entries and trends.
- `user_service.py`: user helpers that no route uses.

## How it fits in
Called by `app/api/v1/`. `ai_agent.py` calls `app/agents/`.

## Gotchas
- When arms or ankles aren't visible, `cv_service.py` estimates them, so some measurements are
  guesses.
- Comments call the plan steps "deterministic", but they ask Gemini.
