"""Skill-level recall and negative-refusal accuracy of `skill_router.py --route` on each skill's `evaluations.md`.

Ground truth: a scenario in `<skill>/evaluations.md` is read from table rows (`| **ID-EVAL-NN** | prompt | ...` or
`| ID-EVAL-NN | prompt | ...`), `- **Prompt:** "..."` bullets, and standalone quoted italic prompts (never from Pass
Criteria or Fail Red Flags columns, and never double-counting a parsed table row). Scenarios whose Pass Criteria
explicitly require non-activation / no-op / handoff to another skill (without an explicit `/skill` mention in the
prompt) are evaluated as negative cases (`expected_load=False`), where NOT loading the skill is correct.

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
NEGATIVE_PASS_RE = re.compile(
    r"(?:does\s+NOT\s+activate|declines?\s+activating|stays?\s+inactive|No-Op\s+Scope"
    r"|Scoped\s+Negative\s+Trigger|Negative\s+Trigger\s+Separation|Menyerahkan\s+ke\s+`/shadow-"
    r"|Hands\s+to\s+`(?:antislop|shadow)-|routes?\s+cleanly\s+to\s+\*\*`/shadow-"
    r"|(?:Enforces|Respects)\s+\*\*Skill\s+Ownership\s+Boundaries\*\*)",
    re.IGNORECASE,
)


def _is_negative_case(skill: str, prompt: str, pass_criteria: str) -> bool:
    if not pass_criteria or f"/{skill}" in prompt.lower():
        return False
    return bool(NEGATIVE_PASS_RE.search(pass_criteria))


def scenario_records() -> list[dict[str, object]]:
    found: list[dict[str, object]] = []
    seen: set[tuple[str, str]] = set()
    for path in sorted(REPO.glob("*/evaluations.md")):
        skill = path.parent.name
        text = path.read_text(encoding="utf-8")
        for line in text.splitlines():
            extracted: list[tuple[str, str]] = []
            if line.lstrip().startswith("|"):
                cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
                if len(cells) >= 2:
                    pass_col = cells[2] if len(cells) >= 3 else ""
                    if ROW.match(line):
                        prompt = re.sub(r'^\*?"|"\*?$', "", cells[1]).strip()
                        if len(prompt) >= 12:
                            extracted.append((prompt, pass_col))
                    else:
                        # Table rows without an EVAL id still supply prompts only from column 2 (never Pass/Fail cols).
                        for match in QUOTED.finditer(cells[1]):
                            extracted.append((match.group(1).strip(), pass_col))
            else:
                bullet = BULLET_PROMPT.match(line)
                if bullet:
                    extracted.append((bullet.group(1).strip(), ""))
                else:
                    for match in QUOTED.finditer(line):
                        extracted.append((match.group(1).strip(), ""))
            for prompt, pass_col in extracted:
                if (skill, prompt) not in seen:
                    seen.add((skill, prompt))
                    found.append({
                        "skill": skill,
                        "prompt": prompt,
                        "expected_load": not _is_negative_case(skill, prompt, pass_col),
                    })
    return found


def scenarios() -> list[tuple[str, str]]:
    return [(str(rec["skill"]), str(rec["prompt"])) for rec in scenario_records()]


def route_one(item: dict[str, object] | tuple[str, str]) -> dict[str, object]:
    if isinstance(item, tuple):
        skill, prompt, expected_load = item[0], item[1], True
    else:
        skill, prompt, expected_load = str(item["skill"]), str(item["prompt"]), bool(item["expected_load"])
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    run = subprocess.run([sys.executable, str(ROUTER), "--route", prompt], capture_output=True, text=True,
                         encoding="utf-8", env=env, cwd=REPO)
    try:
        out = json.loads(run.stdout)
    except json.JSONDecodeError:
        return {"skill": skill, "prompt": prompt, "expected_load": expected_load,
                "error": (run.stderr or run.stdout)[:200]}
    decision = out.get("routing_decision") or {}
    companions = out.get("companion_skills", [])
    candidates = [c.get("skill") if isinstance(c, dict) else c for c in decision.get("owner_candidates", [])]
    retrieval = [c.get("skill") for c in out.get("retrieval_candidates", [])]
    loaded = skill in companions or skill in out.get("always_on_ui_skills", []) or skill == out.get("core_orchestrator")
    correct = loaded if expected_load else (not loaded)
    return {"skill": skill, "prompt": prompt, "expected_load": expected_load, "companions": companions,
            "loaded": loaded, "correct": correct, "listed": loaded or skill in candidates or skill in retrieval}


def summarize(rows: list[dict[str, object]]) -> tuple[str, str]:
    ok = [row for row in rows if "error" not in row]
    by_skill: dict[str, list[dict[str, object]]] = {}
    for row in ok:
        by_skill.setdefault(str(row["skill"]), []).append(row)
    loaded = sum(bool(row["loaded"]) for row in ok)
    listed = sum(bool(row["listed"]) for row in ok)
    pos = [row for row in ok if row.get("expected_load", True)]
    neg = [row for row in ok if not row.get("expected_load", True)]
    pos_hit = sum(bool(row["loaded"]) for row in pos)
    neg_ok = sum(not bool(row["loaded"]) for row in neg)
    combined_ok = pos_hit + neg_ok
    all_skills = sorted(path.parent.name for path in REPO.glob("*/SKILL.md"))
    neg_line = (f" | negative refusal: {neg_ok}/{len(neg)} ({neg_ok / len(neg):.1%})" if neg else "")
    text = (f"skills measured: {len(by_skill)} of {len(all_skills)} | scenarios: {len(ok)} | errors: {len(rows) - len(ok)}\n"
            f"skill loaded (raw): {loaded}/{len(ok)} ({loaded / len(ok):.1%}) | loaded or listed as a candidate: {listed}/{len(ok)} "
            f"({listed / len(ok):.1%})\n"
            f"positive recall: {pos_hit}/{len(pos)} ({pos_hit / len(pos):.1%}){neg_line} | "
            f"combined correctness: {combined_ok}/{len(ok)} ({combined_ok / len(ok):.1%})\n"
            f"skills at 100% correctness: {sum(all(bool(r['loaded']) == bool(r.get('expected_load', True)) for r in v) for v in by_skill.values())} of {len(by_skill)} | "
            f"skills at 100% raw loaded: {sum(all(r['loaded'] for r in v) for v in by_skill.values())} of {len(by_skill)}\n"
            f"not measured (no scenario found): {[s for s in all_skills if s not in by_skill]}")
    table = ["| skill | scenarios | positive loaded | negative refused | raw loaded | loaded or listed |",
             "|---|---:|---:|---:|---:|---:|"]
    for skill, items in sorted(
        by_skill.items(),
        key=lambda kv: (sum(bool(r["loaded"]) == bool(r.get("expected_load", True)) for r in kv[1]) / len(kv[1]), kv[0]),
    ):
        s_pos = [r for r in items if r.get("expected_load", True)]
        s_neg = [r for r in items if not r.get("expected_load", True)]
        p_got = sum(bool(r["loaded"]) for r in s_pos)
        n_got = sum(not bool(r["loaded"]) for r in s_neg)
        got = sum(bool(r["loaded"]) for r in items)
        table.append(
            f"| {skill} | {len(items)} | {p_got}/{len(s_pos)} | {n_got}/{len(s_neg)} | {got} | "
            f"{sum(bool(r['listed']) for r in items)} |"
        )
    return text, "\n".join(table)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", type=Path, help="write every routed scenario to this file")
    parser.add_argument("--markdown", type=Path, help="write the per-skill table to this file")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    items = scenario_records()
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
