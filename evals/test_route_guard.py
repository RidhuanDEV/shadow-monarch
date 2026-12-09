"""Block and allow cases for shadow-monarch/hooks/route_guard.py."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / "shadow-monarch" / "hooks" / "route_guard.py"
sys.path.insert(0, str(HOOK.parent))
import route_guard  # noqa: E402


def prompt(text="buatkan desain"):
    return {"type": "user", "message": {"content": text}}


def tool(name, **data):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": data}]}}


def result():
    return {"type": "user", "message": {"content": [{"type": "tool_result", "content": "ok"}]}}


SKILL = tool("Skill", skill="shadow-design")
GUIDE = tool("Read", file_path="C:\\x\\skills\\shadow-monarch\\reference\\FRONTEND.md")


class RouteGuardTests(unittest.TestCase):
    def assertAllowed(self, message, entries):
        self.assertIsNone(route_guard.problem(message, entries))

    def assertBlocked(self, message, entries, fragment):
        self.assertIn(fragment, route_guard.problem(message, entries) or "")

    def test_trivial_turn_needs_no_receipt(self):
        self.assertAllowed("CSS means Cascading Style Sheets.", [prompt("apa itu css")])

    def test_work_without_receipt_is_blocked(self):
        for call in (SKILL, tool("Edit", file_path="a.ts"),
                     tool("Bash", command="python skill_router.py --route x")):
            self.assertBlocked("done", [prompt(), call, result()], "no load receipt")

    def test_ui_edit_requires_antislop_ui(self):
        edit = tool("Edit", file_path="C:\p\src\Header.tsx")
        self.assertBlocked("Loaded: none | References: none", [prompt(), edit], "antislop-ui")
        self.assertAllowed("Loaded: antislop-ui | References: none",
                           [prompt(), tool("Skill", skill="antislop-ui"), edit])
        self.assertAllowed("Loaded: none | References: none", [prompt(), tool("Edit", file_path="api/routes.py")])

    def test_memory_write_alone_is_not_work(self):
        self.assertAllowed("noted", [prompt(), tool("Write", file_path="C:\\p\\memory\\a.md")])

    def test_earlier_turn_work_does_not_carry_over(self):
        self.assertAllowed("ya", [prompt(), SKILL, result(), prompt("oke makasih")])

    def test_honest_receipt_passes(self):
        message = "Saran.\n\nLoaded: `shadow-design` | References: FRONTEND.md | Skipped: antislop - not UI code"
        self.assertAllowed(message, [prompt(), SKILL, GUIDE])

    def test_skill_loaded_in_earlier_turn_may_be_listed(self):
        self.assertAllowed("Loaded: shadow-design | References: none", [prompt(), SKILL, prompt("lanjut")])

    def test_slash_command_and_skill_file_count_as_loaded(self):
        entries = [prompt("<command-name>/shadow-sec</command-name>"),
                   tool("Read", file_path="/h/.codex/skills/antislop/SKILL.md")]
        self.assertAllowed("Loaded: shadow-sec, antislop | References: none", entries)

    def test_false_skill_claim_is_blocked(self):
        self.assertBlocked("Loaded: shadow-design, antislop-human | References: none",
                           [prompt(), SKILL], "antislop-human")

    def test_false_reference_claim_is_blocked(self):
        self.assertBlocked("Loaded: shadow-design | References: BACKEND.md", [prompt(), SKILL, GUIDE], "BACKEND.md")

    def test_partial_file_name_is_not_a_match(self):
        self.assertBlocked("Loaded: none | References: END.md", [prompt(), GUIDE], "END.md")

    def test_prose_containing_loaded_is_not_a_receipt(self):
        self.assertAllowed("Loaded: the page loads in 2s.", [prompt("kenapa lambat")])

    def test_stop_payload_blocks_once_only(self):
        with tempfile.TemporaryDirectory() as folder:
            transcript = Path(folder) / "t.jsonl"
            transcript.write_text("not json\n" + "\n".join(map(json.dumps, [prompt(), SKILL])), encoding="utf-8")
            payload = {"hook_event_name": "Stop", "transcript_path": str(transcript),
                       "last_assistant_message": "done", "stop_hook_active": False}
            self.assertEqual("block", route_guard.decide(payload)["decision"])
            self.assertIsNone(route_guard.decide({**payload, "stop_hook_active": True}))

    def test_command_line_round_trip_and_bad_input(self):
        def run(stdin):
            return subprocess.run([sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True,
                                  timeout=30, check=True).stdout
        self.assertIn("additionalContext", run(json.dumps({"hook_event_name": "UserPromptSubmit"})))
        self.assertEqual("", run("garbage"))
        self.assertEqual("", run(json.dumps({"hook_event_name": "Stop", "transcript_path": "missing.jsonl"})))

class TraceParserTests(unittest.TestCase):
    def test_trace_reads_main_agent_tool_calls_only(self):
        sys.path.insert(0, str(Path(__file__).parent))
        from run_activation_eval import parse_trace
        side = {**tool("Skill", skill="shadow-video"), "parent_tool_use_id": "t1"}
        text = chr(10).join(["warning", json.dumps(SKILL), json.dumps(side)])
        self.assertEqual({"shadow-design"}, parse_trace(text))
        self.assertIsNone(parse_trace("command failed"))


if __name__ == "__main__":
    unittest.main()
