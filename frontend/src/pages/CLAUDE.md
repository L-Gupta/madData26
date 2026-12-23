# frontend/src/pages/

## Purpose
The four screens, in the order a user sees them.

## Contents
- `Home.jsx`: introduction, register and login.
- `Intake.jsx`: questionnaire and photos. Saves the profile, then requests the prediction.
- `Analyzing.jsx`: a timed animation. The work is already finished by then.
- `Dashboard.jsx`: the plan, in tabs.

## How it fits in
Routes are in `frontend/src/App.jsx`. Login data is kept in `localStorage`.

## Gotchas
- If photo analysis fails, `Intake.jsx` asks for a plan from the profile. If the server fails too,
  it continues anyway.
- `Dashboard.jsx` fills missing values with fixed numbers. See `THREATS.md`.
