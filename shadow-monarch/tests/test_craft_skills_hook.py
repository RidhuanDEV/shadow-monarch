"""The craft hook asks once for the matching skill files, then never gets in the way."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock
import uuid

HOOK = Path(__file__).resolve().parents[1] / "hooks" / "craft_skills.py"
_spec = importlib.util.spec_from_file_location("craft_skills", HOOK)
assert _spec is not None and _spec.loader is not None
craft_skills = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(craft_skills)


def read_entry(path: str) -> dict:
    return {"type": "assistant", "message": {"content": [
        {"type": "tool_use", "name": "Read", "input": {"file_path": path}}]}}


def run(tool: str, entries: list[dict], session: str | None = None, agent: str | None = None) -> dict | None:
    with tempfile.TemporaryDirectory() as folder:
        transcript = Path(folder) / "t.jsonl"
        transcript.write_text("\n".join(json.dumps(e) for e in entries), encoding="utf-8")
        return craft_skills.decide(
            {"hook_event_name": "PreToolUse", "tool_name": tool, "transcript_path": str(transcript),
             "session_id": session or uuid.uuid4().hex, "agent_id": agent})


def reason(result: dict | None) -> str:
    assert result is not None
    return result["hookSpecificOutput"]["permissionDecisionReason"]


class CraftSkillsHookTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        patch = mock.patch.object(craft_skills.tempfile, "gettempdir", return_value=folder.name)
        patch.start()
        self.addCleanup(patch.stop)

    def test_every_listed_file_exists(self) -> None:
        for craft, names in craft_skills.CRAFT_FILES.items():
            for name in names:
                with self.subTest(craft=craft, name=name):
                    self.assertTrue((craft_skills.SKILLS_ROOT / name).is_file())

    def test_first_call_lists_the_skill_files(self) -> None:
        for craft, names in craft_skills.CRAFT_FILES.items():
            with self.subTest(craft=craft):
                text = reason(run(f"mcp__{craft}__anything", []))
                for name in names:
                    self.assertIn(str(craft_skills.SKILLS_ROOT / name), text)

    def test_passes_after_reading_with_windows_paths(self) -> None:
        entries = [read_entry("D:\\work\\skills\\" + n.replace("/", "\\"))
                   for n in craft_skills.CRAFT_FILES["figcraft"]]
        self.assertIsNone(run("mcp__figcraft__create_node", entries))

    def test_lists_only_what_is_missing(self) -> None:
        text = reason(run("mcp__pdfcraft__doc_open", [read_entry("/s/shadow-doc/SKILL.md")]))
        self.assertIn("pdfcraft-mcp.md", text)
        self.assertNotIn("SKILL.md", text)

    def test_skill_tool_counts_as_opening_the_skill(self) -> None:
        entry = {"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": "shadow-doc"}}]}}
        self.assertNotIn("SKILL.md", reason(run("mcp__pdfcraft__doc_open", [entry])))

    def test_reminds_once_per_session_agent_and_craft(self) -> None:
        self.assertIsNotNone(run("mcp__soundcraft__batch", [], "s1"))
        self.assertIsNotNone(run("mcp__soundcraft__batch", [], "s1"), "calls sent together are held together")
        with mock.patch.object(craft_skills, "PARALLEL_SECONDS", -1.0):
            self.assertIsNone(run("mcp__soundcraft__batch", [], "s1"))
        self.assertIsNotNone(run("mcp__effectcraft__get_comp", [], "s1"))
        self.assertIsNotNone(run("mcp__soundcraft__batch", [], "s1", "agent-1"))
        self.assertIsNotNone(run("mcp__soundcraft__batch", [], "s2"))

    def test_ignores_other_tools_and_bad_input(self) -> None:
        self.assertIsNone(run("Bash", []))
        self.assertIsNone(run("mcp__plugin_design_figma__get", []))
        self.assertIsNone(craft_skills.decide(None))
        self.assertIsNone(craft_skills.decide(
            {"hook_event_name": "PreToolUse", "tool_name": "mcp__figcraft__x", "transcript_path": "/none"}))


if __name__ == "__main__":
    unittest.main()
