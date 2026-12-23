# scripts/

## Purpose
Developer scripts, run from the project root.

## Contents
- `verify.sh`: Compiles the backend, then builds the frontend. Stops at the first failure.

## How it fits in
CI (`.github/workflows/ci.yml`) runs `verify.sh`, so a local pass and a CI pass mean the same
thing.

## Gotchas
- There are no backend tests on `main`, so a pass doesn't show that predictions work. PR #1 adds
  some: include them when it merges.
- `npm run lint` is not included: it reports 4 errors. Add it once they are fixed.
