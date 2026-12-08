"""Measure casual Indonesian requests: is an acceptable skill selected at all? Reports numbers; never a pass gate.

    python evals/measure_casual_routing.py [--show-misses]

The set was written before it was first run and is score only: do not tune the router or the owner model on it.
A skill counts when it is the primary, a supporting or a risk reviewer.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
import skill_router  # noqa: E402

FIXTURE = ROOT / "evals" / "fixtures" / "routing-casual-id-2026-12-08.json"
HELD_OUT = ROOT / "evals" / "fixtures" / "routing-casual-id-heldout-2026-12-08.json"
OWNER_STYLE = ROOT / "evals" / "fixtures" / "routing-owner-style-2026-12-08.json"


def selected(prompt: str) -> list[str]:
    decision = skill_router.route_prompt(prompt)["routing_decision"]
    return [decision["primary_skill"], *decision["supporting_skills"], *decision["risk_review_skills"]]


def report(name: str, cases: list[dict], show: bool) -> None:
    misses = [(case, selected(case["prompt"])) for case in cases]
    misses = [(case, got) for case, got in misses if not set(case["expect_any"]) & set(got)]
    print(f"{name}: {len(cases) - len(misses)}/{len(cases)} reach an acceptable skill")
    if show:
        for case, got in misses:
            print(f"  {case['prompt']!r}: got {got}, wanted one of {case['expect_any']}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--show-misses", action="store_true", help="first set only; the held-out set is never listed")
    args = parser.parse_args()
    report("casual-id", json.loads(FIXTURE.read_text(encoding="utf-8")), args.show_misses)
    held = json.loads(HELD_OUT.read_text(encoding="utf-8"))
    report("casual-id-heldout", held["owner"], False)
    noisy = sum(selected(prompt)[0] != "shadow-monarch" for prompt in held["no_specialist"])
    print(f"casual-id-heldout small talk sent to a specialist: {noisy}/{len(held['no_specialist'])}")
    # Modeled on the maintainer's chat phrasing, without real incident details. Used to improve the router, so it is a
    # development set, not an accuracy measure.
    style = json.loads(OWNER_STYLE.read_text(encoding="utf-8"))
    report("owner-style (development)", style["owner"], args.show_misses)
    noisy = [prompt for prompt in style["no_specialist"] if selected(prompt)[0] != "shadow-monarch"]
    print(f"owner-style acknowledgements sent to a specialist: {len(noisy)}/{len(style['no_specialist'])}"
          + (f" {noisy}" if args.show_misses and noisy else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
