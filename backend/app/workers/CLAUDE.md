# backend/app/workers/

## Purpose
Unfinished background jobs. Nothing starts them.

## Contents
- `__init__.py`: package marker.
- `celery_worker.py`: a Celery app that expects Redis. Celery isn't in `backend/requirements.txt`,
  so it can't run as is.
