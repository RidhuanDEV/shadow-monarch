"""Skill-level recall of `skill_router.py --route` on each skill's own evaluation scenarios.

Ground truth: a scenario in `<skill>/evaluations.md` is a task that skill is meant to handle, so the skill should be
loaded for it. Scenarios are read from table rows (`| **ID-EVAL-NN** | prompt | ...` or `| ID-EVAL-NN | prompt | ...`),
`- **Prompt:** "..."` bullets, and quoted italic prompts.
Known limit: some scenarios are negative cases (the skill must NOT activate, or another skill is the right owner), so
the numbers are a baseline for comparing router versions, not a pass/fail gate.

Usage (from anywhere):  python evals/measure_skill_recall.py [--json OUT.json] [--markdown OUT.md] [--workers 4]
Offline and read-only: it only runs the router and reads the evaluation files. It takes several minutes.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import re
import subprocess
import sys

REPO = Path(__file__).resolve().parents[1]
ROUTER = REPO / "shadow-monarch" / "scripts" / "skill_router.py"
ROW = re.compile(r"^\|\s*(?:\*\*)?([A-Z0-9_-]*EVAL[A-Z0-9_-]*)(?:\*\*)?\s*\|(.+)$")
BULLET_PROMPT = re.compile(r'^\s*-\s*\*\*Prompt:\*\*\s*"([^"\n]{12,400})"\s*$')
QUOTED = re.compile(r'\*"([^"\n]{12,400})"\*')


def scenarios() -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for path in sorted(REPO.glob("*/evaluations.md")):
        skill = path.parent.name
        text = path.read_text(encoding="utf-8")
        candidates: list[str] = []
        for line in text.splitlines():
            match = ROW.match(line)
            if match:
                cells = [cell.strip() for cell in match.group(2).split("|")]
                if cells and len(cells[0]) >= 12:
                    candidates.append(re.sub(r'^\*?"|"\*?$', "", cells[0]).strip())
            bullet = BULLET_PROMPT.match(line)
            if bullet:
                candidates.append(bullet.group(1).strip())
        candidates += [m.group(1) for m in QUOTED.finditer(text)]
        for prompt in candidates:
            if (skill, prompt) not in seen:
                seen.add((skill, prompt))
                found.append((skill, prompt))
    return found


def route_one(item: tuple[str, str]) -> dict[str, object]:
    skill, prompt = item
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(ROUTER), "--route", prompt], capture_output=True, text=True,
                         encoding="utf-8", env=env, cwd=REPO)
    try:
        out = json.loads(run.stdout)
    except json.JSONDecodeError:
        return {"skill": skill, "prompt": prompt, "error": (run.stderr or run.stdout)[:200]}
    decision = out.get("routing_decision") or {}
    companions = out.get("companion_skills", [])
    candidates = [c.get("skill") if isinstance(c, dict) else c for c in decision.get("owner_candidates", [])]
    retrieval = [c.get("skill") for c in out.get("retrieval_candidates", [])]
    loaded = skill in companions or skill in out.get("always_on_ui_skills", []) or skill == out.get("core_orchestrator")
    return {"skill": skill, "prompt": prompt, "companions": companions, "loaded": loaded,
            "listed": loaded or skill in candidates or skill in retrieval}


def summarize(rows: list[dict[str, object]]) -> tuple[str, str]:
    ok = [row for row in rows if "error" not in row]
    by_skill: dict[str, list[dict[str, object]]] = {}
    for row in ok:
        by_skill.setdefault(str(row["skill"]), []).append(row)
    loaded = sum(bool(row["loaded"]) for row in ok)
    listed = sum(bool(row["listed"]) for row in ok)
    all_skills = sorted(path.parent.name for path in REPO.glob("*/SKILL.md"))
    text = (f"skills measured: {len(by_skill)} of {len(all_skills)} | scenarios: {len(ok)} | errors: {len(rows) - len(ok)}\n"
            f"skill loaded: {loaded}/{len(ok)} ({loaded / len(ok):.0%}) | loaded or listed as a candidate: {listed}/{len(ok)} "
            f"({listed / len(ok):.0%})\n"
            f"skills at 100% loaded: {sum(all(r['loaded'] for r in v) for v in by_skill.values())} of {len(by_skill)}\n"
            f"not measured (no scenario found): {[s for s in all_skills if s not in by_skill]}")
    table = ["| skill | scenarios | loaded | loaded or listed |", "|---|---:|---:|---:|"]
    for skill, items in sorted(by_skill.items(), key=lambda kv: sum(bool(r["loaded"]) for r in kv[1]) / len(kv[1])):
        got = sum(bool(r["loaded"]) for r in items)
        table.append(f"| {skill} | {len(items)} | {got} | {sum(bool(r['listed']) for r in items)} |")
    return text, "\n".join(table)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", type=Path, help="write every routed scenario to this file")
    parser.add_argument("--markdown", type=Path, help="write the per-skill table to this file")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    items = scenarios()
    print(f"routing {len(items)} scenarios", flush=True)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        rows = list(pool.map(route_one, items))
    text, table = summarize(rows)
    print(text)
    if args.json:
        args.json.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    if args.markdown:
        args.markdown.write_text(table + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
