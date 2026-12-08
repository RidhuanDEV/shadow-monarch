"""Rank skill owners with a complement naive Bayes model built offline from labelled example requests.

The model only orders owners. Scope blocks, negative boundaries, explicit mentions and approvals stay in
skill_router.py. Rebuild it with `python evals/build_owner_model.py`.
"""

from __future__ import annotations

from functools import lru_cache
import json
import math
from pathlib import Path
import re

from skill_retrieval import _keywords, _normalized_words

MODEL_PATH = Path(__file__).with_name("owner_model.json")
WORDS = re.compile(r"[^\W_]+")
# Tuned on holdout-a/b and the router self-test only. Blind-m and the reviewer set are score-only.
SMOOTHING = 0.5
RETRIEVAL_BONUS = 3.0
RULE_BONUS = 8.0
SHORTLIST_BONUS = 3.0
MINIMUM_SCORE = 6.0
UI_BUILD_MINIMUM_SCORE = 11.0


def features(prompt: str) -> set[str]:
    words = WORDS.findall(prompt.casefold())
    found = set(_keywords(_normalized_words(prompt, translate=True), digit_terms=True))
    found.update(word for word in words if len(word) > 2)
    found.update(f"{first}_{second}" for first, second in zip(words, words[1:]))
    found.update("#" + word[:5] for word in words if len(word) > 6)
    return found


@lru_cache(maxsize=2)
def load_model(path: Path = MODEL_PATH) -> tuple[list[str], list[int], dict[str, dict[int, int]]] | None:
    """Return (skills, feature totals per skill, counts by feature), or None when no usable model is installed."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        skills = [str(skill) for skill in data["skills"]]
        counts = {
            str(feature): {int(index): int(count) for index, count in (pair.split(":") for pair in packed.split(","))}
            for feature, packed in data["features"].items()
        }
        totals = [0] * len(skills)
        for row in counts.values():
            for index, count in row.items():
                totals[index] += count
    except (OSError, ValueError, KeyError, TypeError, AttributeError, IndexError):
        return None
    return (skills, totals, counts) if skills and counts else None


def rank(prompt: str, path: Path = MODEL_PATH) -> list[tuple[str, float]]:
    """Score every trained skill for the prompt, best first; empty when the model is unavailable."""
    model = load_model(path)
    if model is None:
        return []
    skills, totals, counts = model
    everything = sum(totals)
    size = SMOOTHING * len(counts)
    matched = [counts[feature] for feature in sorted(features(prompt)) if feature in counts]
    ranked = []
    for index, skill in enumerate(skills):
        others = everything - totals[index] + size
        score = 0.0
        for row in matched:
            total = sum(row.values())
            score += math.log((total + SMOOTHING) / everything) - math.log((total - row.get(index, 0) + SMOOTHING) / others)
        ranked.append((skill, score))
    return sorted(ranked, key=lambda item: (-item[1], item[0]))


def choose(
    prompt: str, shortlist: list[str], excluded: set[str], current: str | None,
    *, current_is_rule: bool = False, minimum: float = MINIMUM_SCORE, path: Path = MODEL_PATH,
) -> str | None:
    """Return the owner with enough evidence, or None to keep the deterministic decision."""
    best: tuple[float, str] | None = None
    for skill, score in rank(prompt, path):
        if skill in excluded:
            continue
        bonus = RULE_BONUS if current_is_rule else RETRIEVAL_BONUS
        score += (bonus if skill == current else 0.0) + (SHORTLIST_BONUS if skill in shortlist else 0.0)
        if best is None or (-score, skill) < (-best[0], best[1]):
            best = (score, skill)
    return best[1] if best is not None and best[0] >= minimum else None
