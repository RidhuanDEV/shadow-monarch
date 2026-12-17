"""Measure playbook lines an agent reads per task: whole recommended playbooks versus recommended_sections.

    python evals/measure_section_output.py [--show-cases]

Reports numbers; never a pass gate. "Before" is every line of every recommended playbook. "After" is the lines
of the recommended sections, plus the whole file for a playbook that has no section above the threshold (the
agent has nothing narrower to read there). Prompts come from evals/activation/cases.json.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

CASES = ROOT / "evals" / "activation" / "cases.json"


def line_count(rel: str) -> int:
    return len((ROOT / rel).read_text(encoding="utf-8", errors="ignore").splitlines())


def measure(prompt: str) -> tuple[int, int, int, int]:
    result = skill_router.route_prompt(prompt)
    playbooks = result["recommended_playbooks"]
    sections = result["recommended_sections"]
    before = sum(line_count(rel) for rel in playbooks)
    covered = {item["path"] for item in sections}
    after = sum(item["end_line"] - item["start_line"] + 1 for item in sections)
    after += sum(line_count(rel) for rel in playbooks if rel not in covered)
    return len(playbooks), len(covered), before, after


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--show-cases", action="store_true")
    args = parser.parse_args()
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    total_before = total_after = with_playbooks = 0
    for case in cases:
        playbooks, narrowed, before, after = measure(case["prompt"])
        total_before += before
        total_after += after
        with_playbooks += bool(playbooks)
        if args.show_cases:
            print(f"{case['id']}: playbooks={playbooks} narrowed={narrowed} lines {before} -> {after}")
    saved = total_before - total_after
    share = (saved / total_before * 100) if total_before else 0.0
    print(f"cases={len(cases)} with_playbooks={with_playbooks} lines_before={total_before} "
          f"lines_after={total_after} saved={saved} ({share:.1f}%)")


if __name__ == "__main__":
    main()
