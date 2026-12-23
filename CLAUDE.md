# Realistic Peak Physique Predictor (madData26)

Estimates a person's realistic physical potential from two photos and a questionnaire, then writes a training, diet and timeline plan.

Built at the MadData 2026 hackathon for people who want honest fitness goals. A user registers, fills in the questionnaire and
uploads front and back photos. The app measures body proportions, predicts potential with trained models, and asks
Gemini for a plan.

## Commands

```bash
# Backend (http://localhost:8000). Needs Python 3.10 to 3.12, because of mediapipe
python -m venv venv && source venv/bin/activate     # Windows: venv\Scripts\activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env
cd backend && alembic upgrade head && uvicorn app.main:app --reload

# Frontend (http://localhost:5173)
cd frontend && npm install && npm run dev

# From the project root: every check. This is the definition of "done".
bash scripts/verify.sh
```

## Layout

Every folder has its own `CLAUDE.md`, and each one builds on those below it. This file is the top.
Start here and go deeper only when you need detail. Rules: `.claude/rules/context-sync.md`.

| Path | What it is |
|---|---|
| `backend/` | FastAPI API, photo analysis, prediction models, plan generation, migrations |
| `frontend/` | React app, built with Vite |
| `render.yaml` | Backend deployment on Render. The frontend is on Vercel |
| `test_gemini.py` | Manual check that the Gemini key works |
| `test_predict.py` | Old manual request script. Its address and token no longer work |
| `run_git.py`, `test_git_file.py`, `push_to_github.bat` | Leftover git helpers. Don't run `push_to_github.bat`: it commits everything and pushes to `main` |
| `docs/specs/` | One spec per feature, from `_TEMPLATE.md` |
| `scripts/verify.sh` | Compiles the backend, then builds the frontend. CI runs the same script |
| `TODO.md` | The whole plan for agents: goal, scope, every feature in build order |
| `PROGRESS.md` | Where we are now, for the user: current task, next task, completed |
| `DECISIONS.md` | Why things are the way they are. Check before proposing a design change |
| `THREATS.md` | Open threats by level, fixed ones at the bottom |
| `.claude/rules/` | Working rules, loaded automatically |

## Keep the project files current

After every finished sub-task, feature or other change to the codebase, update these before moving
on, without being asked. Commit them together with the change.

| File | What to do |
|---|---|
| `PROGRESS.md` | Tick the sub-task and update the status bar. Move a task to Completed only when every sub-task is ticked, then set Next from `TODO.md` |
| `TODO.md` | Change a feature's status when it starts, pauses or finishes. Add features the user agreed to |
| `DECISIONS.md` | Add an entry for each important technical choice: what we chose and why |
| `THREATS.md` | Log new threats, close fixed ones |
| Nested `CLAUDE.md` files | Update the changed folder's file, then its parents if their summary changed |

Read `PROGRESS.md` first in every session, then `TODO.md` to pick or plan work. If a file needs no change, leave it alone. Write only
what happened. If you're unsure a decision was final, mark it `Proposed`.

## Git workflow

- Never commit directly to `main`. Start each piece of work on a branch: `feat/<short-desc>`,
  `fix/<short-desc>`, `exp/<short-desc>` or `chore/<short-desc>`. HIGH threats get their own branch.
- One logical change per commit, made as each unit of work is finished.
- Conventional messages: `feat:`, `fix:`, `refactor:`, `test:`, `exp:`, `docs:`, `chore:`. Subject
  under 72 characters, no period at the end.
- Merge through a pull request. Merging is the user's call.
- Never force-push or hard-reset without explicit confirmation.

## Building a feature

1. Agree on the design first. Write a spec in `docs/specs/` for anything bigger than a small change.
   Mark it `in-progress` in `TODO.md` and make it the current task in `PROGRESS.md`, split into
   sub-tasks.
2. Write tests for the acceptance criteria, then implement.
3. Run `bash scripts/verify.sh` before committing. Fix the code, not the check: never skip, delete
   or loosen a test to get a pass.
4. Fix every open HIGH and MEDIUM threat, then push and open the PR.
5. Report what actually ran. Never claim a pass you didn't see.

## Threats

- Secrets live only in `.env`, which is gitignored. List every variable in `.env.example` with a
  dummy value.
- Log anything that harms production or could in `THREATS.md` as you notice it, and tell the user.
- HIGH: stop and fix it now on its own branch. MEDIUM: fix it on the feature branch before the PR.
  LOW: fix it when convenient. Name the IDs fixed in the PR description. Full steps:
  `.claude/rules/threats.md`.

## Project-specific rules

- Body photos and health details are sensitive. Don't store photos, log measurements, or put them in test data.
- Every step has a fallback: formulas when models are missing, fixed plans when Gemini fails. Make it visible when one is used.
- Library versions in `backend/requirements.txt` must match those the `.pkl` models were trained with.
- Database changes go through Alembic. A new table also needs row level security, as in `0002_enable_rls.py`.
- The models learned from invented data. Don't present their accuracy as real-world accuracy.
