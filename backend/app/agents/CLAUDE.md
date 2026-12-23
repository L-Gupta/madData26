# backend/app/agents/

## Purpose
One Gemini request for each part of the plan.

## Contents
- `__init__.py`: package marker.
- `gemini_client.py`: `call_gemini` and `parse_json`, using only the standard library.
- `workout_agent.py`: potential, muscle gaps and strategy.
- `diet_agent.py`: calories, macros and meals.
- `timeline_agent.py`: how long it takes, with phases and milestones.

## How it fits in
Run in that order by `app/services/ai_agent.py`.

## Gotchas
- On any error each returns a fixed plan instead of raising.
- The JSON keys in a prompt must match the database columns. Unknown keys are dropped when saving.
