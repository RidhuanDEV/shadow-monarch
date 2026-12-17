"""Probes for recommended_sections: precision (must not select) and recall (must select), plus the route guard proof."""

from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "hooks"))
import route_guard  # noqa: E402
import skill_router  # noqa: E402

PLAYBOOK = "\n".join([
    "# Uploads playbook",                      # 1
    "",                                         # 2
    "## Presigned URLs",                        # 3
    "Issue a short lived signed link.",         # 4
    "",                                         # 5
    "## Quota and billing",                     # 6
    "Count storage per tenant.",                # 7
    "```bash",                                  # 8
    "# presigned comment inside a fence",       # 9
    "```",                                      # 10
    "#### Deep note about retention",           # 11
    "Keep the retention window short.",         # 12
    "## Cleanup",                               # 13
    "Remove orphan objects nightly.",           # 14
])
REL = "shadow-x/references/01-uploads.md"


class PlaybookSectionTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        target = self.root / REL
        target.parent.mkdir(parents=True)
        target.write_text(PLAYBOOK, encoding="utf-8")

    def pick(self, prompt: str, playbooks: list[str] | None = None) -> list[dict]:
        return skill_router._recommend_playbook_sections(prompt, [REL] if playbooks is None else playbooks, self.root)

    def headings(self, prompt: str) -> list[str]:
        return [item["heading"] for item in self.pick(prompt)]

    # recall: must select
    def test_recall_heading_hit_returns_exact_lines(self) -> None:
        found = self.pick("implement presigned urls")
        self.assertEqual(
            [(i["heading"], i["start_line"], i["end_line"]) for i in found],
            [("Presigned URLs", 3, 5)],
        )

    def test_recall_two_body_tokens_select_section(self) -> None:
        self.assertEqual(self.headings("count storage usage"), ["Quota and billing"])

    def test_recall_ranges_are_contiguous_and_readable(self) -> None:
        found = self.pick("presigned cleanup orphan objects")
        self.assertEqual([(i["start_line"], i["end_line"]) for i in found], [(3, 5), (13, 14)])
        for item in found:
            self.assertEqual(item["path"], REL)
            self.assertLessEqual(item["start_line"], item["end_line"])

    # precision: must not select
    def test_precision_unrelated_prompt_selects_nothing(self) -> None:
        self.assertEqual(self.pick("tune database indexes for reporting"), [])

    def test_precision_single_weak_body_token_is_below_threshold(self) -> None:
        self.assertEqual(self.pick("storage"), [])

    def test_precision_hash_line_inside_fence_is_not_a_heading(self) -> None:
        sections = skill_router._playbook_sections(PLAYBOOK)
        self.assertNotIn("presigned comment inside a fence", [s[0] for s in sections])
        self.assertEqual([s[0] for s in sections], ["Uploads playbook", "Presigned URLs", "Quota and billing", "Cleanup"])

    def test_precision_level_four_heading_stays_in_parent_section(self) -> None:
        found = self.pick("retention window short")
        self.assertEqual([(i["heading"], i["end_line"]) for i in found], [("Quota and billing", 12)])

    def test_precision_stopwords_and_missing_file_select_nothing(self) -> None:
        self.assertEqual(self.pick("tolong bantu untuk dengan"), [])
        self.assertEqual(self.pick("presigned urls", ["shadow-x/references/missing.md"]), [])

    def test_empty_playbook_list_selects_nothing(self) -> None:
        self.assertEqual(self.pick("presigned urls", []), [])


class RouteGuardOffsetLimitTests(unittest.TestCase):
    def test_read_with_offset_and_limit_counts_as_loaded(self) -> None:
        entries = [{
            "type": "assistant",
            "message": {"content": [{
                "type": "tool_use", "name": "Read",
                "input": {"file_path": "D:\\repo\\shadow-api\\references\\04-idempotent.md", "offset": 10, "limit": 40},
            }]},
        }]
        seen = route_guard.inspect(entries)
        self.assertIn("d:/repo/shadow-api/references/04-idempotent.md", seen["files"])
        message = "Loaded: none | References: 04-idempotent.md | Skipped: none"
        self.assertIsNone(route_guard.problem(message, entries))


if __name__ == "__main__":
    unittest.main()
