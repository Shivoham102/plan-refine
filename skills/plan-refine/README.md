# plan-refine skill

Planner-critic refinement loop. Spawns a Planner agent and a Critic agent in alternating rounds until the plan is approved, then exits plan mode for user review.

## Usage

```
/plan-refine "build an auth system with JWT and refresh tokens"
/plan-refine --rounds 3 "redesign the database schema"
/plan-refine   ← re-runs critic on existing plan.md
```

## Output

Plans saved to `~/.claude/plans/{slug}/plan.md`. Critic gaps saved to `~/.claude/plans/{slug}/gaps.md`.

## Args

| Arg | Default | Description |
|-----|---------|-------------|
| `--rounds N` | 5 | Max planner-critic iterations (1–20) |
| `<brief>` | — | What to plan. Omit to re-invoke on latest existing plan. |
