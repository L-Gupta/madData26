# Threats

Anything that harms production or could: security holes, bugs, rough edges. How to handle each
level is in `.claude/rules/threats.md`.

IDs count up (T-01, T-02, ...) and are never reused. Once fixed, an entry shrinks to its ID and
title and moves to the bottom. Never write a secret's value or exploit steps here.

```
### T-01: <short title>
- **Found:** YYYY-MM-DD, on <branch>
- **Location:** <files or service>
- **Problem:** <what's wrong and what it could cause>
- **Fix:** <what needs to change>
```

## High

### T-01: The progress table is created outside the migrations
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/app/services/progress_service.py`, `backend/alembic/versions/`
- **Problem:** It is made when first used, so it never gets the row level security the other tables have
- **Fix:** Create it in a migration with row level security, and remove the automatic creation

## Medium

### T-02: Default numbers look like real results
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `frontend/src/pages/Dashboard.jsx`, `frontend/src/pages/Intake.jsx`
- **Problem:** If the analysis fails, the dashboard shows fixed numbers as if they were the user's. The frame type always says "Wide"
- **Fix:** Show a clear message, and use the real frame type

### T-03: Login has no attempt limit
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/app/api/v1/auth_routes.py`
- **Problem:** Passwords can be guessed without slowing down, and the reply shows whether an email is registered
- **Fix:** Limit attempts, and use one message for both cases

### T-04: Login tokens are accepted in the address
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/app/core/security.py`, `backend/app/api/v1/`
- **Problem:** Addresses end up in server logs and browser history, and the token with them
- **Fix:** Accept only the `Authorization` header

### T-05: Error details reach users and logs
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/app/api/v1/prediction_routes.py`, `backend/app/agents/`
- **Problem:** Debug output prints full errors, and fallback plans include the error text
- **Fix:** Log errors through a logger, and show a neutral message

## Low

### T-06: Unused and leftover files
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `backend/app/models/models.py`, `run_git.py`, `test_git_file.py`, `push_to_github.bat`, `test_predict.py`
- **Problem:** A second set of model definitions and old helper scripts are confusing, and one of them pushes straight to `main`
- **Fix:** Delete them

### T-07: Frontend lint fails
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `frontend/`
- **Problem:** 4 errors, so lint can't be part of the checks
- **Fix:** Fix them, then add lint to `scripts/verify.sh`

### T-08: The README is out of date
- **Found:** 2026-12-23, on chore/project-template (already on main)
- **Location:** `README.md`
- **Problem:** It names Next.js and other endpoint addresses than the code has
- **Fix:** PR #2 rewrites it: review that first

## Fixed

One line each: `- T-01: <short title>`
