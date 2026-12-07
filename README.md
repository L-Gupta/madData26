# PhysiqueAI

**Two photos in, a structured and bounded transformation plan out: pose-estimated body measurements, a modelled lean-mass ceiling and timeline, and LLM-written workout, nutrition and timeline plans that stay inside those bounds.**

Most fitness apps start from a goal physique and work backwards. PhysiqueAI
starts from the person. It measures proportions from a front and a back
photo, estimates how much lean mass that frame can plausibly carry, and
builds a plan and a timeline around the gap between where the user is and
where that ceiling is. The ceiling comes from a model, so the plan is bounded
rather than aspirational.

Built at MadData 2026 as a full stack: a FastAPI backend with MediaPipe
computer vision and scikit-learn/XGBoost models, a React dashboard, and a
database with authentication.

> **Not medical or nutritional advice.** The ML models are trained on
> *synthetic* data generated from literature-style rules (see
> [What the models are](#what-the-models-are-and-are-not)), body fat is
> estimated from a formula and not measured, and the written plans come from
> an LLM. Treat every number as a rough estimate.

## What it does

| Stage | What happens | Code |
|---|---|---|
| **1. Photo validation** | Decodes a front and a back image, checks that a full body is visible, and rejects with a reason (`no_pose_detected`, `low_confidence`) if not | [cv_service.py](backend/app/services/cv_service.py) |
| **2. Body measurements** | MediaPipe Pose extracts landmarks; shoulder and hip width, torso, leg and arm length and a symmetry score are computed and normalized by height | [cv_service.py](backend/app/services/cv_service.py) |
| **3. Feature vector** | Combines the measurements with age, sex, height, weight and training inputs, and estimates body fat with the Deurenberg formula | [features.py](backend/app/ML/features.py) |
| **4. Frame type** | A random-forest classifier assigns a narrow, balanced or wide frame, using labels from a 3-cluster KMeans fit | [train_frame.py](backend/app/ML/train_frame.py) |
| **5. Peak lean mass** | An XGBoost regressor predicts the maximum natural lean mass for the frame, from which the lean-mass gap and peak FFMI follow | [train_peak.py](backend/app/ML/train_peak.py) |
| **6. Timeline** | An XGBoost regressor predicts months to the peak, with optimistic and conservative bounds | [train_timeline.py](backend/app/ML/train_timeline.py) |
| **7. Plans** | Three Gemini-backed modules write a workout strategy, a nutrition plan and a phased timeline, run in dependency order and saved to the database | [agents/](backend/app/agents/) |
| **8. Dashboard** | Current versus peak, per-muscle gaps, timeline phases and milestones, workout and diet plans | [frontend/](frontend/) |

```
  front + back photo ─► MediaPipe pose ─► height-normalized measurements
                                                   │
        age · sex · height · weight ───────────────┤
                                                   ▼
                      frame classifier ─► peak lean mass ─► months to peak
                                                   │
                                                   ▼
        workout module ─► diet module ─► timeline module   (Gemini, JSON out)
                                                   │
                                                   ▼
                       database  ◄── FastAPI ──►  React dashboard
```

The three planning modules run in order. The workout module sets the
strategy (bulk, cut or recomp), the diet module sets calories and macros from
it, and the timeline module uses both to lay out three phases and three
milestones. The user's consistency score changes the timeline and the
explanation the plan gives for it. If a Gemini call fails, each module falls
back to a fixed default plan and says so in its reasoning field.

## What the models are and are not

| Model | Algorithm | Trained on | What it learns |
|---|---|---|---|
| Frame type | KMeans (k = 3) labels, then a random-forest classifier | 4,000 synthetic samples | To reproduce a structural clustering |
| Peak lean mass | XGBoost regressor, cross-validated | 4,000 synthetic samples | An FFMI ceiling of about 24.5 (male) and 21.0 (female), adjusted by frame type, plus noise |
| Timeline | XGBoost regressor, cross-validated | 4,000 synthetic samples | Months to close the lean-mass gap at an assumed monthly gain rate |

The training data comes from
[synth_data.py](backend/app/ML/synth_data.py), which draws demographics and
proportions from distributions and **defines the peak-mass and timeline
labels with explicit formulas**. The models therefore learn those formulas.
Their cross-validation scores measure how well they recover the generator,
not how well they predict a real person's physique. No real-world dataset or
outcome data is used.

Body fat is not measured from the photos; it comes from the Deurenberg
formula `1.20·BMI + 0.23·age − 10.8·sex − 5.4`.

## Quick start

Requires Python 3.11 (the Docker image uses it, and the committed `.pkl` models match the pinned library
versions in [backend/requirements.txt](backend/requirements.txt)), Node 18+
and a Gemini API key.

```sh
# Backend
python -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
cp backend/.env.example backend/.env          # set GEMINI_API_KEY and JWT_SECRET
cd backend
alembic upgrade head                          # create the schema
uvicorn app.main:app --reload                 # http://localhost:8000/docs

# Frontend, in another terminal
cd frontend
npm install
npm run dev                                   # http://localhost:5173
```

Without `DATABASE_URL` the backend uses a local SQLite file. The ML models
are already committed; to retrain them, run `python -m app.ML.train_all` from
`backend/`.

### Configuration

| Variable | Purpose |
|---|---|
| `GEMINI_API_KEY` | Key for the planning modules (the default model is `gemini-2.0-flash`) |
| `JWT_SECRET` | Signing secret for authentication |
| `JWT_EXPIRATION_SECONDS` | Token lifetime (default 3600) |
| `DATABASE_URL` | Postgres connection string; SQLite when unset |
| `CORS_ORIGINS`, `CORS_ORIGIN_REGEX` | Allowed frontend origins |
| `ENVIRONMENT` | `development` or `production` |

## API

All routes are under `/api/v1`.

| Method | Route | Purpose |
|---|---|---|
| `POST` | `/auth/register`, `/auth/login` | Create an account and sign in |
| `GET` | `/auth/me` | Current user |
| `GET`, `PATCH` | `/user/profile` | Intake data: age, sex, height, weight, experience, days available, consistency, diet |
| `POST` | `/predict` | Upload front and back photos with `front_pose_type=front` and `back_pose_type=back`; runs the full pipeline |
| `GET` | `/predict/{scan_id}` | Retrieve a scan |
| `GET` | `/plan` | Latest workout, diet and timeline plan |
| `POST` | `/plan/regenerate` | Rebuild the plan from the latest analysis and profile |
| `POST`, `GET` | `/progress`, `/progress/history`, `/progress/metrics` | Log progress and read it back |

## Deployment

The reference setup is Vercel for the frontend, Render for the backend and
Supabase for Postgres:

```
Browser ─► Vercel (frontend/, Vite build) ─► Render (backend/, Docker, FastAPI) ─► Supabase Postgres
```

1. **Supabase.** Create a project and copy the **Session pooler** connection
   string. Direct connections are IPv6-only and fail from Render. Alembic
   creates the tables on boot, and the migrations enable Row Level Security.
2. **Render.** Create a Blueprint from this repository.
   [render.yaml](render.yaml) builds [backend/Dockerfile](backend/Dockerfile).
   Set `DATABASE_URL`, `GEMINI_API_KEY` and `CORS_ORIGINS`. The container
   runs `alembic upgrade head` and then starts the server; health check is
   `GET /health`. A free instance has 512 MB of RAM and may run out of memory
   during image analysis.
3. **Vercel.** Import the repository with `frontend` as the root directory
   and set `VITE_API_BASE_URL` to `https://<service>.onrender.com/api/v1`.
   It is baked in at build time, so redeploy after changing it.

## Repository layout

```
backend/
  app/
    api/v1/       auth, user, predict, plan, progress routes
    services/     CV service, plan and progress persistence
    ML/           features, synthetic data, training scripts, inference, models/
    agents/       Gemini client and the workout, diet and timeline modules
    models/       SQLAlchemy tables
    schemas/      Pydantic request and response models
  alembic/        migrations
frontend/         React 19, Vite, Tailwind, Recharts
render.yaml       backend blueprint
```

## Limits

- **Synthetic training data.** The model outputs are consistent with the
  assumptions written into the generator, and that is all they show.
- **Estimated body composition.** Body fat comes from a formula, so users
  with unusual muscle mass or proportions are mis-estimated.
- **Photo sensitivity.** Pose estimation needs a full-body, well-lit photo
  against a plain background. Orientation of front and back is not enforced,
  because MediaPipe misclassifies it on valid photos.
- **LLM-written plans.** The workout, diet and timeline text is generated, not
  clinically validated, and varies from call to call. Each output is parsed
  as JSON, and an unparseable or failed call is replaced by fixed defaults.
- **No outcome validation.** Nothing has been checked against real
  progress data.
- **Stale test scripts.** `test_predict.py` and similar root-level scripts are
  ad hoc checks, not an automated test suite.

## Credits

Built at MadData 2026 by the PhysiqueAI team.
