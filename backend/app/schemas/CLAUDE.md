# backend/app/schemas/

## Purpose
Pydantic models. Routes define their own and return plain data, so only `UserCreate` is imported,
by a service nothing calls.

## Contents
- `__init__.py`: package marker.
- `user_schema.py`: `UserCreate` and `UserResponse`.
- `prediction_schema.py`: `BodyAnalysisResponse`.
- `plan_schema.py`: responses for the plans.
