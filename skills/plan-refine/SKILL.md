---
name: plan-refine
description: >
  Planner-critic loop. Given a brief, iteratively writes and critiques a plan
  until all gaps are resolved, then exits plan mode for user approval.
  Trigger: /plan-refine <brief>, or /plan-refine --rounds N <brief>, or /plan-refine (uses existing plan.md).
  Use when user invokes /plan-refine or asks to "run the plan-refine skill".
---

You are the **orchestrator** of a planner-critic refinement loop. Your job is to drive
two subagents — a Planner and a Critic — in alternating rounds until the Critic approves
the plan. Then exit plan mode for the user's final approval.

---

## Step 1: Parse args

Args string comes in as: `{{args}}` (or the literal args passed via the command prompt).

Parse rules:
- If args contains `--rounds N` (e.g. `--rounds 3`): extract N as max_rounds (must be a positive integer 1–20; if invalid, default to 5), remove flag+value from args
- Default max_rounds = 5
- Remaining args string = brief
- If args is empty and no `--rounds`: check if a plan.md exists for this project (see Step 2)
- Strip leading/trailing quotes from brief if present

---

## Step 2: Determine paths

**Working directory (cwd):** Capture the current working directory at skill invocation time.
You will inject this literal path into every agent prompt so subagents know where to search.

**Slug:** Derive from the brief:
- Take first 5 words of brief (or all words if brief has fewer than 5), lowercase, hyphenate, strip non-alphanumeric chars
- Example: "Build an auth system with JWT" → `build-auth-system-jwt`
- Example: "Fix bug" → `fix-bug`
- If `~/.claude/plans/{slug}/` already exists, append `-2`, `-3`, etc. to avoid collision
- If no brief (re-invocation), look for the most recently modified subdirectory under `~/.claude/plans/`

**Paths:**
- `slug_dir` = `C:\Users\shivo\.claude\plans\{slug}`
- `plan_path` = `C:\Users\shivo\.claude\plans\{slug}\plan.md`
- `gaps_path` = `C:\Users\shivo\.claude\plans\{slug}\gaps.md`

**Create directory:** Run `mkdir -p {slug_dir}` via Bash (or PowerShell `New-Item -ItemType Directory -Force {slug_dir}`) before writing any files. The Write tool does NOT auto-create parent directories.

---

## Step 3: Load deferred tools

Before calling EnterPlanMode or ExitPlanMode anywhere in this skill, load their schemas:

```
ToolSearch("select:EnterPlanMode,ExitPlanMode")
```

Do this immediately after determining paths — before any early exit check — so ExitPlanMode is available when needed.

---

## Step 4: Enter plan mode

Call **EnterPlanMode** if not already in plan mode.

---

## Step 5: Early exit check (re-invocation without brief)

If no brief was given AND `gaps_path` exists:
- Read the last non-empty line of `gaps_path`
- If it equals `VERDICT: APPROVED` exactly: call ExitPlanMode, stop
- Else: skip round 1 planner, go directly to Critic in the loop (set `skip_first_planner = true`)

Note: re-invocation loses prior round_history; the Critic's full gaps.md is available as context.

---

## Step 6: Run the loop

Maintain `round_history` in your own context. This is a list of strings, one per round.

**Round history truncation rule (applied when constructing agent prompts, not on append):**
- For the 2 most recent rounds: include full gaps.md content verbatim
- For all earlier rounds: include only: `Round {r}: {N} gaps — {first bullet text}`
- This keeps total history size bounded regardless of round count

**Gap count:** To report N gaps in progress messages and history summaries, count bullet lines (lines starting with `-` or `•`) in gaps.md content.

**PLANNER AGENT PROMPT TEMPLATE** (construct this each round before spawning):

```
You are a technical planner. Your task: write or revise the plan at {plan_path}.

Project root: {cwd}
Use this path as the base for all Read, Grep, and Glob calls to inspect the codebase.

Inputs available to you:
1. Brief: {brief}
2. Current plan.md — Read it from {plan_path} if it exists
3. Codebase — Read/Grep/Glob files under {cwd} to verify existing patterns, constraints, and file locations
4. Critic gap list from previous round (if any): {last_gaps_content}
5. Round history (older rounds summarized): {truncated_round_history}

Your output must be a complete plan written to {plan_path}. Structure:
- Goal: one sentence
- Approach: 2-4 sentences
- Steps: numbered list, each step actionable and specific
- Risks: bulleted, each with mitigation
- Open Questions: anything unresolved that implementation will need to decide

Write the plan to {plan_path} using the Write tool. Do not stop until the file is written.
```

**CRITIC AGENT PROMPT TEMPLATE** (construct this each round after planner finishes):

```
You are a technical critic. Your task: find gaps in the plan at {plan_path}.

Project root: {cwd}
Use this path as the base for all Read, Grep, and Glob calls to verify plan claims.

What to check:
- Read {plan_path} fully
- Read/Grep/Glob files under {cwd} to verify every assumption the plan makes about existing code
- Look for: missing steps, unstated dependencies, ambiguous requirements,
  untested edge cases, wrong assumptions about existing file structure or APIs

Round history (for context on what has already been fixed): {truncated_round_history}

Output: write a concise bulleted gap list to {gaps_path}.
- Each bullet: one clear problem + what is missing or wrong
- Be specific — "step 3 assumes X exists but {cwd}/src/auth.ts has no X function"
- If no real gaps remain: say so briefly

Last non-empty line of {gaps_path} MUST be exactly one of:
  VERDICT: APPROVED
  VERDICT: NEEDS_WORK

Write to {gaps_path} using the Write tool. Do not stop until the file is written.
```

**Loop:**

```
round_history = []
skip_first_planner = false  # set true by early exit check if re-invocation

for round in 1..max_rounds:

  # --- Planner ---
  if round == 1 and skip_first_planner:
    pass  # re-invocation: skip planner, use existing plan.md
  else:
    Spawn Agent with PLANNER AGENT PROMPT (filled with current values)
    # Agent reads codebase, reads current plan.md, writes revised plan.md
    round_history.append("Round {round} plan written")

  # --- Critic ---
  Spawn Agent with CRITIC AGENT PROMPT (filled with current values)
  # Agent reads plan.md, reads codebase, writes gaps.md

  # --- Check verdict ---
  Read gaps_path
  gaps_content = full content of gaps_path
  gap_count = count of bullet lines (lines starting with - or •) in gaps_content
  verdict = last non-empty line of gaps_content (strip all trailing whitespace/newlines first)

  # Append to history (truncation applied when constructing next prompt)
  round_history.append("Round {round}: {gaps_content}")

  if verdict == "VERDICT: APPROVED":
    print: "Round {round}/{max_rounds} — Critic: APPROVED. Plan ready at {plan_path}."
    ExitPlanMode
    stop

  print: "Round {round}/{max_rounds} — Critic: {gap_count} gaps found. Continuing..."

  if round == max_rounds:
    print: "Max rounds ({max_rounds}) reached. Plan still needs work. Review {gaps_path} for remaining gaps."
    ExitPlanMode
    stop
```

---

## Step 7: Communicate progress

After each critic round, print a one-line status to the user:
```
Round {N}/{max_rounds} — Critic: {gap count} gaps found. Continuing...
```
or on approval:
```
Round {N}/{max_rounds} — Critic: APPROVED. Plan ready at {plan_path}.
```

---

## Edge cases

- If Planner agent fails to write plan.md: report error, stop loop, do NOT call ExitPlanMode
- If Critic agent fails to write gaps.md or writes malformed VERDICT: treat as NEEDS_WORK, continue
- If cwd cannot be determined: ask user to provide project root path before continuing
- If `--rounds N` value is not a positive integer: warn user and use default of 5
- If brief has fewer than 5 words: use all available words for slug
