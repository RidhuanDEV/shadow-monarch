#!/usr/bin/env python3
"""PreToolUse hook for the ArtCraft MCP servers: opens the matching skill before the first craft call.

The first call to a craft in a session is held back once, with the list of skill files that were not read yet.
After those files are read, or after that one reminder, every call passes. Unreadable input always passes.
The reminder is recorded in a small file under the system temp folder, per session, agent and craft.
Set SHADOW_CRAFT_SKILLS=off to disable.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import time

SKILLS_ROOT = Path(__file__).resolve().parents[2]
TASTE = "shadow-design/references/visual-direction-and-taste.md"
CRAFT_FILES: dict[str, tuple[str, ...]] = {
    "figcraft": (
        "shadow-design/SKILL.md", "shadow-design/references/figcraft-mcp.md", TASTE, "antislop-ui/SKILL.md",
    ),
    "vectorcraft": (
        "shadow-illustration/SKILL.md", "shadow-illustration/references/vectorcraft-mcp.md", TASTE,
    ),
    "photocraft": (
        "shadow-illustration/SKILL.md", "shadow-illustration/references/photocraft-mcp.md",
        "shadow-illustration/references/raster-production.md",
    ),
    "designcraft": (
        "shadow-illustration/SKILL.md", "shadow-illustration/references/designcraft-mcp.md", TASTE,
        "shadow-illustration/references/color-print-and-optimization.md",
    ),
    "effectcraft": (
        "shadow-video/SKILL.md", "shadow-video/references/effectcraft-mcp.md",
        "shadow-video/references/motion-art-direction.md",
    ),
    "soundcraft": ("shadow-video/SKILL.md", "shadow-video/references/soundcraft-mcp.md"),
    "pdfcraft": ("shadow-doc/SKILL.md", "shadow-doc/references/pdfcraft-mcp.md"),
}
TOOL = re.compile(r"^mcp__(" + "|".join(CRAFT_FILES) + r")__")
PARALLEL_SECONDS = 3.0  # calls sent together with the first one are held back with it


def _opened(entry: dict) -> tuple[set[str], set[str]]:
    """Lower-case paths read, and skill names loaded, by one transcript entry."""
    paths: set[str] = set()
    skills: set[str] = set()
    content = (entry.get("message") or {}).get("content")
    for block in content if isinstance(content, list) else []:
        if not isinstance(block, dict) or block.get("type") != "tool_use":
            continue
        data = block.get("input") or {}
        if block.get("name") == "Read" and data.get("file_path"):
            paths.add(str(data["file_path"]).replace("\\", "/").lower())
        elif block.get("name") == "Skill" and data.get("skill"):
            skills.add(str(data["skill"]).split(":")[-1].lower())
    return paths, skills


def already_reminded(payload: dict, craft: str) -> bool:
    """Record the reminder and tell whether an earlier one exists. An unwritable temp folder counts as reminded."""
    key = "|".join((str(payload.get("session_id")), str(payload.get("agent_id")), craft))
    note = Path(tempfile.gettempdir()) / "shadow-craft-skills" / hashlib.sha256(key.encode()).hexdigest()[:32]
    try:
        note.parent.mkdir(exist_ok=True)
        try:
            note.touch(exist_ok=False)
            return False
        except FileExistsError:
            return time.time() - note.stat().st_mtime > PARALLEL_SECONDS
    except OSError:
        return True


def missing_files(craft: str, transcript: str) -> list[str]:
    """Skill files for this craft that the session has not opened yet."""
    paths: set[str] = set()
    skills: set[str] = set()
    for line in transcript.splitlines():
        if '"tool_use"' not in line:
            continue
        try:
            entry = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(entry, dict):
            new_paths, new_skills = _opened(entry)
            paths |= new_paths
            skills |= new_skills
    missing = []
    for name in CRAFT_FILES[craft]:
        skill = name.split("/", 1)[0]
        if name.endswith("/SKILL.md") and skill in skills:
            continue
        if not any(path.endswith("/" + name.lower()) for path in paths) and (SKILLS_ROOT / name).is_file():
            missing.append(name)
    return missing


def decide(payload: object) -> dict | None:
    if not isinstance(payload, dict) or payload.get("hook_event_name") != "PreToolUse":
        return None
    match = TOOL.match(str(payload.get("tool_name", "")))
    if match is None:
        return None
    craft = match.group(1)
    try:
        transcript = Path(str(payload["transcript_path"])).read_text(encoding="utf-8", errors="replace")
    except (KeyError, OSError):
        return None
    missing = missing_files(craft, transcript)
    if not missing or already_reminded(payload, craft):
        return None
    listing = "; ".join(str(SKILLS_ROOT / name) for name in missing)
    reason = (f"Craft skills for {craft}: read these files with the Read tool, then repeat the call: {listing}. "
              "This reminder appears once per craft in a session and is not a refusal by the user.")
    return {"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": reason,
    }}


def main() -> int:
    if os.environ.get("SHADOW_CRAFT_SKILLS", "").lower() == "off":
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
