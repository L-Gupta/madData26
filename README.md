# Coachify

Coachify compares projected joint proportions from front and back photos
and offers separate training and nutrition suggestions based on a user profile.
The photo report marks which view supported each result and can withhold a
measurement if landmarks are unusable or the two views disagree. It reports
dimensionless 2D ratios and deterministic sensitivity ranges under an assumed
landmark perturbation. The active scan does not estimate body composition,
genetic potential, or absolute body dimensions.

[Design, benchmark, and reproduction instructions](docs/pose-measurements.md)

## Run locally

Use Python 3.11 or 3.12 and Node.js 22. From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r backend/requirements.txt
cd backend
alembic upgrade head
uvicorn app.main:app --reload
```

In another terminal, run:

```sh
cd frontend
npm ci
npm run dev
```

Open the frontend at <http://localhost:5173> and the API docs at
<http://localhost:8000/docs>. Set an independent `JWT_SECRET` before sharing
an instance. The pose pipeline runs locally. Gemini is optional for
profile-based planning suggestions.

## API

- `POST /api/v1/predict` takes two labelled image uploads and returns an
  authenticated scan ID, pose report, and profile-based planning suggestions.
- `GET /api/v1/predict/{scan_id}` retrieves the owner's scan. Historical
  scans have a null `pose_report`.
- `GET /api/v1/plan` and `POST /api/v1/plan/regenerate` retrieve or update the
  profile-based plan independently of the scan.

## Deployment (Vercel + Render + Supabase)

```
Browser ──► Vercel (frontend/, static Vite build)
              │  VITE_API_BASE_URL
              ▼
           Render (backend/, Docker, FastAPI) ──► Supabase Postgres
```

Deploy in this order, since each step produces a URL the next one needs.

### 1. Supabase (database)
1. Create a project and note the database password.
2. **Connect → Session pooler** → copy the URI. Use the pooler string (`...pooler.supabase.com:5432`), not the "Direct connection": direct is IPv6-only and Render can't reach it.
   It looks like `postgresql://postgres.<project-ref>:<password>@aws-0-<region>.pooler.supabase.com:5432/postgres`
   (URL-encode special characters in the password).
3. Nothing else to do: tables are created by Alembic when the backend boots, and the migrations enable Row Level Security so the public Supabase REST API can't read your tables.

### 2. Render (backend)
1. **New → Blueprint** → select this repo. Render reads [render.yaml](render.yaml) and builds [backend/Dockerfile](backend/Dockerfile).
2. When prompted, set:
   | Variable | Value |
   |---|---|
   | `DATABASE_URL` | the Supabase Session pooler URI from step 1 |
   | `GEMINI_API_KEY` | your Gemini key |
   | `CORS_ORIGINS` | your Vercel URL (`https://<app>.vercel.app`); you can fill it in after step 3 |
   | `CORS_ORIGIN_REGEX` | optional, e.g. `https://<app>-.*\.vercel\.app` to allow Vercel preview deploys |

   `JWT_SECRET` is generated automatically; `ENVIRONMENT=production` is preset.
3. On every boot the container runs `alembic upgrade head` and then starts uvicorn. Health check: `GET /health`.
4. Note the service URL (`https://<service>.onrender.com`).

The free instance has 512 MB RAM and sleeps after 15 minutes idle (first request takes ~30–60 s to wake). If it gets OOM-killed during image analysis, change `plan: free` to `plan: starter` in `render.yaml`.

### 3. Vercel (frontend)
1. **Add New → Project** → import the repo, set **Root Directory** to `frontend` (Vite is auto-detected; [frontend/vercel.json](frontend/vercel.json) adds the SPA fallback for react-router).
2. Add the environment variable `VITE_API_BASE_URL` = `https://<service>.onrender.com/api/v1` (it is baked in at build time, so redeploy after changing it).
3. Deploy, then put the resulting Vercel URL into `CORS_ORIGINS` on Render if you haven't yet.

### Local development against Postgres (optional)
Copy `backend/.env.example` to `backend/.env`. Without `DATABASE_URL` the backend uses a local SQLite file. Run `alembic upgrade head` from `backend/` before starting the server. The pose report migration preserves historical rows.

---

## Original project

The original hackathon team contributed the React interface, FastAPI services,
pose extraction, ML experiments, and planning workflow. The training code is
retained under `backend/app/ML/` for historical experiments.
