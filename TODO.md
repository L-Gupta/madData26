# TODO: Realistic Peak Physique Predictor (madData26)

The whole plan: scope, long-term goal, and every feature in build order. Written for the Claude
agents building the project. `PROGRESS.md` is the user's short view of where we are now.

> Drafted on 2026-12-23 from the README and the code. Features marked `paused` are suggestions the user
> has not agreed to. Change one to `todo` to approve it.

## Goal

People get a physical goal that fits their body and their habits, instead of a generic ideal. Done means the
measurements are trustworthy, the plan reflects them, and the user can see where each number comes from.

## Scope

**In scope:** accounts, a questionnaire, photo measurements, potential prediction, training, diet and timeline plans, and progress tracking.

**Out of scope:** not recorded. To be decided by the user (for example medical advice).

## How agents use this file

1. Pick the first feature, top to bottom, that is `todo` and whose dependencies are all `done`.
   If one is already `in-progress`, continue that one instead.
2. Set it to `in-progress` and make it the current task in `PROGRESS.md`, with its sub-tasks.
3. When every sub-task is ticked, set it to `done`, then update Completed and Next in `PROGRESS.md`.
4. If nothing can be picked, stop and tell the user why.

| Status | Meaning |
|---|---|
| `todo` | Ready once its dependencies are done |
| `in-progress` | Being built |
| `paused` | Waiting on the user. Say what for |
| `human-only` | Agents must not touch it. Say why |
| `done` | Every sub-task finished |

Agents may change statuses and add features the user agreed to. Changing the goal, the scope or the
order is the user's call: suggest it, don't do it.

## Roadmap

Milestones in order, each one a usable step toward the goal. Features inside are in build order.

```
### Milestone 1: <what works at the end of it>
- **<Feature>** · slug: `<slug>` · status: todo · depends on: none
  - <what it does and why it's needed>
```

### Milestone 1: Hackathon demo, deployable
- **Photo to plan flow** · slug: `scan-to-plan` · status: done · depends on: none
- **Render, Vercel and Supabase deployment** · slug: `deployment` · status: done · depends on: `scan-to-plan`

### Milestone 2: Trustworthy results
- **Better photo measurements** · slug: `pose-quality` · status: in-progress · depends on: `scan-to-plan`
  - Open as PR #1, with the first backend tests.
- **Honest dashboard** · slug: `honest-dashboard` · status: paused · depends on: `pose-quality`
  - Show when a number is a default or a fallback. Covers T-02.

### Milestone 3: Follow-through
- **Progress tracking screen** · slug: `progress-ui` · status: paused · depends on: `scan-to-plan`
  - The API exists, but no screen uses it.

## Later

Ideas that aren't part of the plan yet. Agents don't pick from here.
