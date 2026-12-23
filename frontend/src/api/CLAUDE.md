# frontend/src/api/

## Purpose
Backend access.

## Contents
- `client.js`: `apiClient`, a thin layer over `fetch` that adds the login token.

## How it fits in
Used by every page except `Analyzing.jsx`. The address comes from `VITE_API_BASE_URL`, or
`/api/v1`.

## Gotchas
- It returns the raw response. Callers check `ok` and set the content type themselves.
