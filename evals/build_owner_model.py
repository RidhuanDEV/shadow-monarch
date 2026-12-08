"""Build shadow-monarch/scripts/owner_model.json from the labelled trigger fixtures.

    python evals/build_owner_model.py            # write the model
    python evals/build_owner_model.py --check    # exit 1 when the committed model is stale

Training data: blind sets C to L. Holdout A/B tune the constants; blind M, and any reviewer set, are never read here.
Add new examples as a new fixture in TRAINING, never by editing a scored set.
"""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-monarch" / "scripts"))
from owner_model import MODEL_PATH, features  # noqa: E402

TRAINING = (*(f"wave2-trigger-blind-{letter}.json" for letter in "cdefghijkl"), "owner-train-2026-12-05.json", "owner-train-2026-12-08.json", "owner-train-2026-12-08-marketing.json", "owner-train-2026-12-08-pentest.json", "owner-train-2026-12-08-init.json")
MINIMUM_COUNT = 2


def build() -> str:
    skills = sorted(path.parent.name for path in ROOT.glob("*/SKILL.md"))
    position = {skill: index for index, skill in enumerate(skills)}
    counts: dict[str, Counter[int]] = defaultdict(Counter)
    for name in TRAINING:
        for case in json.loads((ROOT / "evals" / "fixtures" / name).read_text(encoding="utf-8")):
            owner = case.get("expected_primary")
            if owner in position:
                for feature in features(case["prompt"]):
                    counts[feature][position[owner]] += 1
    packed = {
        feature: ",".join(f"{index}:{count}" for index, count in sorted(row.items()))
        for feature, row in sorted(counts.items()) if sum(row.values()) >= MINIMUM_COUNT
    }
    return json.dumps({"schema_version": 1, "training": list(TRAINING), "skills": skills, "features": packed},
                      ensure_ascii=False, separators=(",", ":"), indent=None).replace('","', '",\n"') + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = build()
    if args.check:
        current = MODEL_PATH.read_text(encoding="utf-8") if MODEL_PATH.exists() else ""
        print("PASS" if current == text else "STALE: run python evals/build_owner_model.py")
        return 0 if current == text else 1
    MODEL_PATH.write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {MODEL_PATH.relative_to(ROOT).as_posix()} ({len(text.encode('utf-8'))} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
