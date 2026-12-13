#!/usr/bin/env python3
"""Walk the Shadow Prompt menu in references/MENU.md and turn answers into a load list.

  prompt_menu.py show [answer ...]   next question, or the final skill and reference list plus a prompt brief
  prompt_menu.py check               validate the menu against the skills folder

Answers are option numbers in the order asked; a multi question takes `1,3`.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1]
BRIEF = [
    "Tujuan: apa hasil yang diharapkan, dalam satu kalimat",
    "Konteks: bahasa dan stack, versi, proyek atau klien, bagian kode atau berkas yang terkait",
    "Data dan sumber: berkas, tabel, tautan, atau contoh yang boleh dipakai",
    "Batasan: yang tidak boleh diubah, izin yang belum diberikan, tenggat",
    "Selesai bila: tes atau bukti apa yang harus terlihat",
    "Bentuk jawaban: ringkas, rencana dulu, atau langsung dikerjakan",
]
MENU = SKILL / "references" / "MENU.md"
HEADING = re.compile(r"^## (?P<id>[A-Z][A-Z0-9]*) \| (?P<mode>single|multi) \| (?P<text>.+)$")


def parse(text: str) -> dict[str, dict]:
    questions: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        heading = HEADING.match(line)
        if heading:
            if heading["id"] in questions:
                raise ValueError(f"duplicate question {heading['id']}")
            current = questions[heading["id"]] = {"id": heading["id"], "mode": heading["mode"],
                                                   "text": heading["text"].strip(), "options": []}
        elif line.startswith("## "):
            raise ValueError(f"bad question heading: {line}")
        elif line.startswith("- ") and current is not None:
            label, *fields = [part.strip() for part in line[2:].split("|")]
            option = {"label": label, "load": [], "refs": [], "next": None}
            for field in fields:
                key, _, value = field.partition(":")
                if key == "load":
                    option["load"] = [item.strip() for item in value.split(",") if item.strip()]
                elif key == "refs":
                    option["refs"] = [item.strip() for item in value.split(",") if item.strip()]
                elif key == "next":
                    option["next"] = value.strip()
                else:
                    raise ValueError(f"unknown field in: {line}")
            current["options"].append(option)
    return questions


def resolve_ref(token: str, skills_root: Path) -> list[Path]:
    """Files a `skill:code` reference points to. Exactly one is expected."""
    skill, _, code = token.partition(":")
    folder = skills_root / skill / "references"
    if not skill or not code or not folder.is_dir():
        return []
    return sorted(path for path in folder.glob("*.md") if path.stem == code or path.name.startswith(code + "-"))


def walk(questions: dict[str, dict], answers: list[str]) -> dict:
    question_id, load, refs = "Q1", [], []
    for position, answer in enumerate(answers, start=1):
        if question_id is None:
            raise ValueError(f"answer {position} given after the menu ended")
        question = questions[question_id]
        try:
            picks = [int(part) for part in answer.split(",")]
        except ValueError:
            raise ValueError(f"answer {position} must be option numbers, got {answer!r}") from None
        if len(picks) > 1 and question["mode"] != "multi":
            raise ValueError(f"question {question_id} takes one answer")
        if any(not 1 <= pick <= len(question["options"]) for pick in picks):
            raise ValueError(f"question {question_id} has options 1 to {len(question['options'])}")
        if len(set(picks)) > 1 and any(question["options"][i-1]["label"] == "Tidak ada" for i in picks):
            raise ValueError("Tidak ada cannot be combined with another answer")
        following = None
        for pick in sorted(set(picks)):
            option = question["options"][pick - 1]
            load.extend(name for name in option["load"] if name not in load)
            refs.extend(token for token in option["refs"] if token not in refs)
            following = following or option["next"]
        question_id = following
    if question_id is None:
        paths = []
        for skill in load:
            if not (SKILL.parent / skill / "SKILL.md").is_file():
                raise ValueError(f"Missing skill: {skill}")
        for token in refs:
            matches = resolve_ref(token, SKILL.parent)
            if len(matches) != 1:
                raise ValueError(f"Missing or ambiguous reference: {token}")
            paths.append(matches[0].relative_to(SKILL.parent).as_posix())
        return {"done": True, "load": load, "references": paths, "brief": BRIEF}
    question = questions[question_id]
    return {"done": False, "load": load, "references": refs, "question": {"id": question_id, "mode": question["mode"],
            "text": question["text"], "options": [option["label"] for option in question["options"]]}}


def problems(questions: dict[str, dict], skills: set[str]) -> list[str]:
    found: list[str] = []
    reached: set[str] = set()
    loadable: set[str] = set()
    skills_root = SKILL.parent
    referenced: set[str] = set()

    def visit(question_id: str, trail: tuple[str, ...]) -> None:
        if question_id in trail:
            found.append(f"loop: {' > '.join(trail + (question_id,))}")
            return
        if question_id not in questions:
            found.append(f"missing question {question_id}")
            return
        reached.add(question_id)
        for option in questions[question_id]["options"]:
            loadable.update(option["load"])
            for token in option["refs"]:
                referenced.add(token)
                if len(resolve_ref(token, skills_root)) != 1:
                    found.append(f"reference {token} does not resolve to exactly one file")
            if option["next"]:
                visit(option["next"], trail + (question_id,))

    visit("Q1", ())
    for question in questions.values():
        if not 2 <= len(question["options"]) <= 4:
            found.append(f"{question['id']} has {len(question['options'])} options, allowed 2 to 4")
    found += [f"unreachable question {name}" for name in sorted(set(questions) - reached)]
    found += [f"unknown skill {name}" for name in sorted(loadable - skills)]
    found += [f"skill not on any path: {name}" for name in sorted(skills - loadable - {SKILL.name})]
    layered = sorted((skills_root / "shadow-ai-eng" / "references").glob("*.md"))
    for path in layered:
        if not any(path in resolve_ref(token, skills_root) for token in referenced):
            found.append(f"reference not on any path: shadow-ai-eng/references/{path.name}")
    return found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("command", choices=["show", "check"])
    parser.add_argument("answers", nargs="*")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        questions = parse(MENU.read_text(encoding="utf-8"))
        if args.command == "check":
            skills = {path.parent.name for path in SKILL.parent.glob("*/SKILL.md")}
            found = problems(questions, skills)
            print("\n".join(found) or f"menu ok: {len(questions)} questions, {len(skills)} skills installed")
            return 1 if found else 0
        print(json.dumps(walk(questions, args.answers), ensure_ascii=False, indent=2))
        return 0
    except (OSError, ValueError, KeyError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
