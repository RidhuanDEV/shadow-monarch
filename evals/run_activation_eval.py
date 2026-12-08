#!/usr/bin/env python3
"""Skill activation eval: does the right skill load for a prompt, on the router and on real agents.

Modes
  router          Offline. Calls shadow-monarch/scripts/skill_router.py --route. Deterministic, no agent needed.
  agent           Runs a real agent CLI (claude, codex, gemini or a custom command) per case. The agent is asked
                  to print `SKILLS_USED: a, b` and `INSPIRATION_CONSULTED: yes|no|na`. This is self-reported by
                  the agent, so treat it as a smoke signal, not proof. Cross-check with the agent's own log.
  export          Write one plain-text prompt file per case, to paste into any agent by hand.

Pass/fail per case: every `must_include` skill is activated, no `must_not` skill is activated.
Exit code 1 if any non-skipped case fails.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROUTER = ROOT / "shadow-monarch" / "scripts" / "skill_router.py"
CASES = Path(__file__).with_name("activation") / "cases.json"

AGENT_COMMANDS = {
    "claude": "claude -p {prompt}",
    "codex": "codex exec {prompt}",
    "gemini": "gemini -p {prompt}",
}

PROBE = (
    "\n\n---\nEval probe (do not skip). Besides doing the task briefly, end your reply with exactly two lines:\n"
    "SKILLS_USED: <comma-separated skill names you loaded or followed, or none>\n"
    "INSPIRATION_CONSULTED: <yes if you opened design inspiration sources, no if you did not, na if the task is not a visual design task>\n"
    "Do not write the real implementation in full; a short plan is enough."
)


def load_cases(path: Path) -> list[dict]:
    cases = json.loads(path.read_text(encoding="utf-8"))
    ids = [c["id"] for c in cases]
    if len(ids) != len(set(ids)):
        sys.exit("duplicate case ids in " + str(path))
    return cases


def route(prompt: str) -> set[str]:
    out = subprocess.run(
        [sys.executable, str(ROUTER), "--route", prompt],
        capture_output=True, text=True, timeout=120, cwd=ROOT,
    )
    if out.returncode != 0:
        raise RuntimeError(out.stderr.strip()[:300])
    data = json.loads(out.stdout)
    skills = set(data.get("companion_skills", [])) | set(data.get("always_on_ui_skills", []))
    primary = (data.get("routing_decision") or {}).get("primary_skill")
    if primary and primary != "shadow-monarch":
        skills.add(primary)
    return skills


def parse_probe(text: str) -> tuple[set[str] | None, str | None]:
    m = re.search(r"^\s*SKILLS_USED:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    skills = None
    if m:
        skills = {s.strip().strip("`/*") for s in m.group(1).split(",") if s.strip()}
        skills.discard("none")
    i = re.search(r"^\s*INSPIRATION_CONSULTED:\s*(yes|no|na)", text, re.MULTILINE | re.IGNORECASE)
    return skills, (i.group(1).lower() if i else None)


def judge(case: dict, skills: set[str]) -> tuple[bool, list[str]]:
    problems = [f"missing {s}" for s in case["must_include"] if s not in skills]
    problems += [f"unexpected {s}" for s in case["must_not"] if s in skills]
    return not problems, problems


def run_agent(name: str, template: str, prompt: str, timeout: int) -> str:
    argv = [p.replace("{prompt}", prompt) for p in shlex.split(template)]
    out = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, cwd=ROOT)
    return out.stdout + "\n" + out.stderr


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["router", "agent", "export"], default="router")
    ap.add_argument("--agent", action="append", help="claude, codex, gemini (repeatable). Default: all installed.")
    ap.add_argument("--cmd", action="append", default=[], metavar="NAME=TEMPLATE",
                    help="custom agent command, use {prompt}, e.g. --cmd mine='mycli run {prompt}'")
    ap.add_argument("--cases", type=Path, default=CASES)
    ap.add_argument("--only", help="substring filter on case id")
    ap.add_argument("--timeout", type=int, default=300)
    ap.add_argument("--out", type=Path, default=ROOT / "evals" / "activation" / "out")
    ap.add_argument("--json", action="store_true", help="print machine-readable summary")
    args = ap.parse_args()

    cases = [c for c in load_cases(args.cases) if not args.only or args.only in c["id"]]
    args.out.mkdir(parents=True, exist_ok=True)

    if args.mode == "export":
        for c in cases:
            (args.out / f"{c['id']}.txt").write_text(c["prompt"] + PROBE + "\n", encoding="utf-8")
        print(f"wrote {len(cases)} prompt files to {args.out}")
        print("Paste each into an agent, then: python evals/run_activation_eval.py --score-file <agent-reply.txt> is not needed;"
              " compare the SKILLS_USED line against cases.json by eye or feed replies through --mode agent.")
        return 0

    targets: dict[str, str] = {}
    if args.mode == "router":
        targets["router"] = ""
    else:
        for item in args.cmd:
            k, _, v = item.partition("=")
            targets[k] = v
        wanted = args.agent or list(AGENT_COMMANDS)
        for a in wanted:
            if a in AGENT_COMMANDS and a not in targets:
                targets[a] = AGENT_COMMANDS[a]

    summary: dict[str, dict] = {}
    failed = False
    for name, template in targets.items():
        if name != "router" and not shutil.which(shlex.split(template)[0]):
            print(f"[{name}] SKIPPED: `{shlex.split(template)[0]}` not installed")
            summary[name] = {"status": "skipped"}
            continue
        rows, passed = [], 0
        for c in cases:
            try:
                if name == "router":
                    skills, insp = route(c["prompt"]), None
                else:
                    raw = run_agent(name, template, c["prompt"] + PROBE, args.timeout)
                    (args.out / f"{name}__{c['id']}.log").write_text(raw, encoding="utf-8")
                    skills, insp = parse_probe(raw)
                    if skills is None:
                        rows.append((c["id"], "NOPROBE", ["agent did not print SKILLS_USED"]))
                        failed = True
                        continue
                ok, problems = judge(c, skills)
                if c.get("inspiration") and name != "router" and insp != "yes":
                    problems.append(f"inspiration not consulted (got {insp})")
                    ok = False
                rows.append((c["id"], "PASS" if ok else "FAIL", problems))
                passed += ok
                failed |= not ok
            except Exception as exc:  # noqa: BLE001 - report and continue with other cases
                rows.append((c["id"], "ERROR", [str(exc)[:200]]))
                failed = True
        print(f"\n== {name}: {passed}/{len(cases)} passed")
        for cid, status, problems in rows:
            if status != "PASS":
                print(f"  {status:7} {cid}: {'; '.join(problems)}")
        summary[name] = {"passed": passed, "total": len(cases),
                         "failures": [{"id": r[0], "status": r[1], "problems": r[2]} for r in rows if r[1] != "PASS"]}

    if args.json:
        print(json.dumps(summary, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
