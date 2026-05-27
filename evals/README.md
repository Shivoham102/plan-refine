# Evals

Component tests for the plan-refine skill. Tests planner and critic agent behaviors in
isolation via `claude -p`, without needing a full Claude Code tool session.

## What's tested

| Test | What it checks |
|------|---------------|
| Planner (8 briefs) | Output has all 5 required sections: Goal / Approach / Steps / Risks / Open Questions |
| Critic (flawed plan) | Last line is valid `VERDICT: X` AND is `NEEDS_WORK` for a plan with known gaps |

## Run

Requires `claude` CLI on PATH and authenticated.

```bash
# Generate snapshot (calls real LLM)
uv run python evals/llm_run.py

# Score snapshot (no LLM, reads results.json)
python evals/measure.py

# Use a cheaper model
PLAN_REFINE_MODEL=claude-haiku-4-5 uv run python evals/llm_run.py
```

## Integration smoke test (manual)

To test the full skill with real tool use (Agent spawning, file writes, plan mode):

1. Open Claude Code in any project directory
2. Run: `/plan-refine "add user authentication"`
3. Verify:
   - `~/.claude/plans/add-user-authentication/plan.md` created with Goal/Approach/Steps/Risks/Open Questions
   - `~/.claude/plans/add-user-authentication/gaps.md` created ending with `VERDICT: APPROVED` or `VERDICT: NEEDS_WORK`
   - Progress messages printed: `Round N/5 — Critic: ...`
   - Plan mode exited on completion

Test `--rounds` flag:
```
/plan-refine --rounds 2 "add dark mode"
```
Verify loop stops after 2 rounds max.

Test re-invocation:
```
/plan-refine
```
With an existing `plan.md` — verify critic runs on existing plan without spawning planner first.

## Files

- `prompts/briefs.txt` — one brief per line, fed to planner eval
- `prompts/flawed_plan.md` — plan with intentional gaps, fed to critic eval
- `llm_run.py` — runs `claude -p` per test case, writes `snapshots/results.json`
- `measure.py` — scores snapshot, prints table
- `snapshots/results.json` — committed source of truth, regenerate when SKILL.md changes
