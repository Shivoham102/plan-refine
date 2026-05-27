# plan-refine plugin

Claude Code plugin — planner-critic refinement loop skill.

## Structure

```
.claude-plugin/plugin.json       — plugin manifest
.claude-plugin/marketplace.json  — marketplace listing
skills/plan-refine/SKILL.md      — skill definition (orchestrator instructions)
skills/plan-refine/README.md     — skill docs
skills/plan-refine/evals/        — trigger eval test cases
commands/plan-refine.toml        — /plan-refine slash command
skills-lock.json                 — skill dependency lockfile
```

## How the skill works

The skill orchestrates two subagents:
- **Planner**: reads the brief + codebase, writes `plan.md`
- **Critic**: reads `plan.md` + codebase, writes `gaps.md` with a `VERDICT: APPROVED` or `VERDICT: NEEDS_WORK` on the last line

Loop runs up to `max_rounds` (default 5). On `APPROVED`, exits plan mode for user review.

## Plans directory

`~/.claude/plans/{slug}/` — one subdirectory per brief, slug derived from first 5 words.

## Testing locally

The plugin is registered in `~/.claude/plugins/installed_plugins.json` as `plan-refine@local`.
Restart Claude Code after any changes to `SKILL.md` or `plugin.json`.
