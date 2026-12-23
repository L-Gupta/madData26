# Decisions

Important choices about how this project is built, and why. Append-only: never rewrite an old entry: add a new one
that supersedes it.

```
## ADR-001: <the decision in a few words>
Date: YYYY-MM-DD
Status: Proposed | Accepted | Superseded by ADR-NNN
Context: what forced a choice
Decision: what we chose
Alternatives considered: what lost, and why
Consequences: what this makes easier and harder
```

---

The entries below were reconstructed on 2026-12-23 from the code, comments and git history. "Not recorded"
means the reason was never written down.

## ADR-001: Three Gemini steps in a fixed order
Date: 2026-02-22
Status: Accepted
Context: A plan needs training, diet and timeline that fit together
Decision: Run training, then diet, then timeline, each using the earlier results
Alternatives considered: Not recorded
Consequences: Easy to follow. Three requests in a row make it slower

## ADR-002: Every AI and model step has a fallback
Date: 2026-02-22
Status: Accepted
Context: A missing key or model must not block the user
Decision: Use formulas and fixed plans instead
Alternatives considered: Not recorded
Consequences: The flow always finishes, but failures can go unnoticed

## ADR-003: Models are trained on generated data
Date: 2026-02-22
Status: Accepted
Context: Not recorded
Decision: Generate 4,000 plausible people and train on them
Alternatives considered: Not recorded
Consequences: No real data needed. The models can only repeat the assumptions in the generator

## ADR-004: Trained models are committed
Date: 2026-10-19
Status: Accepted
Context: The deployed service needs them at start
Decision: Keep the `.pkl` files in git and pin the library versions
Alternatives considered: Training during deployment
Consequences: Simple deployment. Upgrading a library means training again

## ADR-005: Supabase Postgres with row level security and no policies
Date: 2026-10-19
Status: Accepted
Context: Supabase exposes public tables through its own REST API
Decision: Turn on row level security in a migration. The backend's role bypasses it
Alternatives considered: Not recorded
Consequences: The REST API is locked out. Every new table needs the same step

## ADR-006: Refuse unsafe production settings
Date: 2026-10-19
Status: Accepted
Context: Development defaults must never reach production
Decision: Stop at startup if the login secret is weak or the database is SQLite
Alternatives considered: Not recorded
Consequences: A wrong setup fails immediately instead of running insecurely
