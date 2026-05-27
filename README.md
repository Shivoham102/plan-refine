# plan-refine

Claude Code plugin — planner-critic refinement loop.

Automates the workflow: write plan → find gaps → fix gaps → repeat → approve.

## Usage

```
/plan-refine "build an auth system with JWT and refresh tokens"
/plan-refine --rounds 3 "redesign the database schema"
/plan-refine   ← re-runs critic on existing plan.md
```

## How it works

1. **Planner agent** writes a structured plan (Goal / Approach / Steps / Risks / Open Questions)
   by reading your brief and inspecting the actual codebase.
2. **Critic agent** reads the plan and the codebase, finds gaps (missing steps, wrong assumptions,
   unstated dependencies), and writes a verdict: `APPROVED` or `NEEDS_WORK`.
3. Gaps feed back to the Planner. Loop repeats until approved or max rounds hit.
4. On approval, plan mode exits and the final plan is presented for your review before implementation.

Plans saved to: `~/.claude/plans/{slug}/plan.md`

## Install (local)

Add to `~/.claude/plugins/installed_plugins.json`:

```json
"plan-refine@local": [{
  "scope": "user",
  "installPath": "C:\\Users\\shivo\\Projects\\plan-refine",
  "version": "1.0.0",
  "installedAt": "2026-05-26T00:00:00.000Z",
  "lastUpdated": "2026-05-26T00:00:00.000Z"
}]
```

Restart Claude Code after editing.

## Publish

To share on GitHub so others can install via `claude plugin install github:you/plan-refine`:
1. Push this repo to GitHub
2. Users run: `claude plugin install github:yourusername/plan-refine`

## Known limitations

- `EnterPlanMode`/`ExitPlanMode` are deferred tools — the skill loads their schemas via
  `ToolSearch` before any call site. Verify this works outside of plan mode in a fresh session.
- Local install via `installed_plugins.json` edit is unverified — may require a
  `claude plugin install path:...` CLI command instead.
- Re-invocation (`/plan-refine` with no args) loses prior `round_history`; the Critic still
  has access to the existing `gaps.md` for context.
