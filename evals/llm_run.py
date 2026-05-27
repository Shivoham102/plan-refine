"""
Component evals for plan-refine skill.

Tests two sub-agent behaviors in isolation via `claude -p`:

  1. planner  — given a brief, does output contain all required sections?
  2. critic   — given a plan, does output end with a valid VERDICT line?
               For the deliberately flawed plan, VERDICT must be NEEDS_WORK.

These test the core behavioral contracts of the planner and critic prompts
without requiring a full Claude Code session with tool use.

Run: uv run python evals/llm_run.py
     PLAN_REFINE_MODEL=claude-haiku-4-5 uv run python evals/llm_run.py
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
from pathlib import Path

EVALS = Path(__file__).parent
PROMPTS = EVALS / "prompts"
SNAPSHOT = EVALS / "snapshots" / "results.json"

PLANNER_SYSTEM = """\
You are a technical planner. Given a brief, write a complete implementation plan.

Your output MUST contain exactly these five sections (use these exact headings):
## Goal
## Approach
## Steps
## Risks
## Open Questions

Each section must have content. Steps must be a numbered list. Risks must be bulleted with mitigations.
"""

CRITIC_SYSTEM = """\
You are a technical critic. Given an implementation plan, find gaps: missing steps,
unstated dependencies, ambiguous requirements, wrong assumptions, untested edge cases.

Write a concise bulleted gap list. Each bullet: one clear problem + what is missing.

The LAST non-empty line of your response MUST be exactly one of:
  VERDICT: APPROVED
  VERDICT: NEEDS_WORK

No other text after the verdict line.
"""


def run_claude(prompt: str, system: str) -> str:
    cmd = ["claude", "-p", "--system-prompt", system]
    if model := os.environ.get("PLAN_REFINE_MODEL"):
        cmd += ["--model", model]
    cmd.append(prompt)
    out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return out.stdout.strip()


def claude_version() -> str:
    try:
        out = subprocess.run(
            ["claude", "--version"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


def main() -> None:
    briefs = [b.strip() for b in (PROMPTS / "briefs.txt").read_text().splitlines() if b.strip()]
    flawed_plan = (PROMPTS / "flawed_plan.md").read_text()

    print(f"=== plan-refine evals: {len(briefs)} briefs + 1 flawed plan ===", flush=True)

    results: dict = {
        "metadata": {
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "claude_cli_version": claude_version(),
            "model": os.environ.get("PLAN_REFINE_MODEL", "default"),
            "n_briefs": len(briefs),
        },
        "planner": [],
        "critic_flawed": None,
    }

    print("\n[planner] running briefs...", flush=True)
    for brief in briefs:
        print(f"  {brief[:60]}", flush=True)
        output = run_claude(f"Brief: {brief}", PLANNER_SYSTEM)
        results["planner"].append({"brief": brief, "output": output})

    print("\n[critic] running on flawed plan...", flush=True)
    output = run_claude(flawed_plan, CRITIC_SYSTEM)
    results["critic_flawed"] = {"plan": flawed_plan, "output": output}

    SNAPSHOT.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT.write_text(json.dumps(results, ensure_ascii=False, indent=2))
    print(f"\nWrote {SNAPSHOT}")


if __name__ == "__main__":
    main()
