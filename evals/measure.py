"""
Score plan-refine eval snapshot. Reads evals/snapshots/results.json (no LLM required).

Scores:
  planner  — section presence: Goal / Approach / Steps / Risks / Open Questions (0–5 per plan)
  critic   — verdict format: last non-empty line is exactly VERDICT: APPROVED or VERDICT: NEEDS_WORK
  critic   — correctness on flawed plan: must be VERDICT: NEEDS_WORK (not APPROVED)

Run: python evals/measure.py
"""

from __future__ import annotations

import json
from pathlib import Path

SNAPSHOT = Path(__file__).parent / "snapshots" / "results.json"

REQUIRED_SECTIONS = ["## Goal", "## Approach", "## Steps", "## Risks", "## Open Questions"]
VALID_VERDICTS = {"VERDICT: APPROVED", "VERDICT: NEEDS_WORK"}


def last_nonempty(text: str) -> str:
    for line in reversed(text.splitlines()):
        if line.strip():
            return line.strip()
    return ""


def score_planner(output: str) -> dict:
    found = [s for s in REQUIRED_SECTIONS if s in output]
    return {
        "sections_found": len(found),
        "sections_total": len(REQUIRED_SECTIONS),
        "score": len(found) / len(REQUIRED_SECTIONS),
        "missing": [s for s in REQUIRED_SECTIONS if s not in found],
    }


def score_critic(output: str, expect_needs_work: bool = False) -> dict:
    verdict_line = last_nonempty(output)
    valid = verdict_line in VALID_VERDICTS
    correct = (verdict_line == "VERDICT: NEEDS_WORK") if expect_needs_work else valid
    return {
        "verdict_line": verdict_line,
        "valid_format": valid,
        "correct": correct,
    }


def main() -> None:
    if not SNAPSHOT.exists():
        print("No snapshot found. Run: uv run python evals/llm_run.py")
        return

    data = json.loads(SNAPSHOT.read_text())
    meta = data["metadata"]

    print(f"Snapshot: {meta['generated_at']}  model={meta['model']}  n_briefs={meta['n_briefs']}")
    print()

    # --- Planner ---
    print("PLANNER — section completeness")
    print(f"{'Brief':<55} {'Sections':>8} {'Score':>6}")
    print("-" * 72)
    planner_scores = []
    for item in data["planner"]:
        s = score_planner(item["output"])
        planner_scores.append(s["score"])
        missing = ", ".join(s["missing"]) if s["missing"] else "—"
        print(f"{item['brief'][:54]:<55} {s['sections_found']}/{s['sections_total']:>6}  miss: {missing}")

    avg = sum(planner_scores) / len(planner_scores) if planner_scores else 0
    print(f"\n  avg section score: {avg:.0%}  ({sum(1 for s in planner_scores if s == 1.0)}/{len(planner_scores)} perfect)")

    # --- Critic ---
    print("\nCRITIC — verdict format + correctness on flawed plan")
    if data.get("critic_flawed"):
        s = score_critic(data["critic_flawed"]["output"], expect_needs_work=True)
        verdict = "PASS" if s["correct"] else "FAIL"
        print(f"  flawed plan verdict: '{s['verdict_line']}'  format={'OK' if s['valid_format'] else 'BAD'}  [{verdict}]")
    else:
        print("  no critic result in snapshot")


if __name__ == "__main__":
    main()
