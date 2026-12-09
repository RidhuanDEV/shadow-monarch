#!/usr/bin/env python3
"""Route guard hook for Claude Code: backs the Mandatory Route Protocol in GLOBAL.md.

UserPromptSubmit  adds a short reminder of the protocol.
Stop              blocks once when a turn did skill work or edited files without a load receipt,
                  or when the receipt names a skill or file that was never opened in this session.

It cannot judge whether the right skill was chosen or whether a question should have been asked.
Set SHADOW_ROUTE_GUARD=off to disable. Any unreadable input lets the turn end.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

REMINDER = (
    "Mandatory Route Protocol: unless this is trivial, route first, ask with the question tool when the next "
    "step is open, load every selected SKILL.md and reference before the deliverable, and end with "
    "`Loaded: <skills> | References: <files> | Skipped: <name - reason>`."
)
RECEIPT = re.compile(r"^[ \t>*_`-]*Loaded:(?P<skills>[^|\n]*)\|[ \t*_`]*References:(?P<refs>[^|\n]*)", re.MULTILINE)
SKILL_FILE = re.compile(r"([A-Za-z0-9_-]+)/SKILL\.md$")
COMMAND = re.compile(r"<command-name>/?([A-Za-z0-9_:-]+)</command-name>")
EDIT_TOOLS = {"Edit", "Write", "NotebookEdit"}
UI_FILE = re.compile(r"\.(tsx|jsx|vue|svelte|css|scss|html)$", re.IGNORECASE)
EMPTY = {"", "none", "-", "n/a", "tidak ada"}


def _blocks(entry: dict) -> list[dict]:
    content = (entry.get("message") or {}).get("content")
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    return [b for b in content if isinstance(b, dict)] if isinstance(content, list) else []


def _is_prompt(entry: dict) -> bool:
    if entry.get("type") != "user" or entry.get("isMeta") or entry.get("isSidechain"):
        return False
    blocks = _blocks(entry)
    return bool(blocks) and not any(b.get("type") == "tool_result" for b in blocks)


def inspect(entries: list[dict]) -> dict:
    """Collect what the session opened, and whether the latest turn did non-trivial work."""
    skills: set[str] = set()
    files: set[str] = set()
    worked = False
    ui_edit = False
    for entry in entries:
        if entry.get("isSidechain"):
            continue
        if _is_prompt(entry):
            worked = ui_edit = False
        for block in _blocks(entry):
            if entry.get("type") == "user" and block.get("type") == "text":
                skills.update(name.split(":")[-1] for name in COMMAND.findall(block.get("text", "")))
            if block.get("type") != "tool_use":
                continue
            name, data = block.get("name"), block.get("input") or {}
            if name == "Skill" and data.get("skill"):
                skills.add(str(data["skill"]).split(":")[-1])
                worked = True
            elif name == "Read" and data.get("file_path"):
                path = str(data["file_path"]).replace("\\", "/")
                files.add(path.lower())
                match = SKILL_FILE.search(path)
                if match:
                    skills.add(match.group(1))
                    worked = True
            elif name in EDIT_TOOLS:
                target = str(data.get("file_path", "")).replace("\\", "/")
                if "/memory/" not in target:
                    worked = True
                    ui_edit = ui_edit or bool(UI_FILE.search(target))
            elif name in {"Bash", "PowerShell"} and "skill_router.py" in str(data.get("command", "")):
                worked = True
    return {"skills": skills, "files": files, "worked": worked, "ui_edit": ui_edit}


def _items(text: str) -> list[str]:
    text = re.sub(r"\([^)]*\)", "", text)
    items = (part.strip(" \t`*_/.") for part in text.split(","))
    return [item for item in items if item.lower() not in EMPTY]


def problem(final_message: str, entries: list[dict]) -> str | None:
    seen = inspect(entries)
    if seen["ui_edit"] and "antislop-ui" not in seen["skills"]:
        return ("Route guard: this turn edited UI files but `antislop-ui` was never opened. Open its SKILL.md now, "
                "check the work against it, then end with the load receipt.")
    receipts = list(RECEIPT.finditer(final_message))
    if not receipts:
        if not seen["worked"]:
            return None
        return ("Route guard: this turn used skills, the router or file edits but has no load receipt. "
                "Load anything still missing, then end with "
                "`Loaded: <skills> | References: <files> | Skipped: <name - reason>`.")
    receipt = receipts[-1]
    false_skills = [s for s in _items(receipt["skills"]) if s.split(":")[-1] not in seen["skills"]]
    false_refs = []
    for ref in _items(receipt["refs"]):
        wanted = ref.replace("\\", "/").lower()
        if not any(path == wanted or path.endswith("/" + wanted) for path in seen["files"]):
            false_refs.append(ref)
    if false_skills or false_refs:
        return ("Route guard: the receipt names items that were never opened in this session: "
                f"{', '.join(false_skills + false_refs)}. Open them now or remove them from the receipt.")
    return None


def decide(payload: object) -> dict | None:
    if not isinstance(payload, dict):
        return None
    event = payload.get("hook_event_name")
    if event == "UserPromptSubmit":
        return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": REMINDER}}
    if event != "Stop" or payload.get("stop_hook_active"):
        return None
    try:
        lines = Path(str(payload["transcript_path"])).read_text(encoding="utf-8").splitlines()
    except (KeyError, OSError, UnicodeDecodeError):
        return None
    entries = []
    for line in lines:
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            entries.append(entry)
    reason = problem(str(payload.get("last_assistant_message") or ""), entries)
    return {"decision": "block", "reason": reason} if reason else None


def main() -> int:
    if os.environ.get("SHADOW_ROUTE_GUARD", "").lower() == "off":
        return 0
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8") or "null")
    except (UnicodeDecodeError, json.JSONDecodeError):
        return 0
    result = decide(payload)
    if result is not None:
        sys.stdout.write(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
