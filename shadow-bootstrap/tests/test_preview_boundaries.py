from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import preview_scaffold as scaffold


class PreviewBoundaryTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def run_cli(self, *args: str) -> tuple[int, dict]:
        output = io.StringIO()
        with mock.patch.object(sys, "argv", ["preview_scaffold.py", *args]), contextlib.redirect_stdout(output):
            code = scaffold.main()
        return code, json.loads(output.getvalue())

    def test_cli_reports_each_status_with_its_exit_code(self) -> None:
        code, result = self.run_cli(str(self.root / "new"), "--profile", "cli", "--capability", "ci")
        self.assertEqual((code, result["status"], len(result["deliverables"])), (0, "PREVIEW", 3))
        (self.root / "user.txt").write_text("keep")
        code, result = self.run_cli(str(self.root), "--profile", "cli")
        self.assertEqual((code, result["status"], result["existing_entries"], result["deliverables"]),
                         (1, "REVIEW_EXISTING", ["user.txt"], []))
        code, result = self.run_cli(str(self.root / "user.txt"), "--profile", "cli")
        self.assertEqual((code, result["status"]), (1, "BLOCKED"))
        self.assertIn("not a directory", result["reason"])

    def test_profile_is_mandatory(self) -> None:
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            self.run_cli(str(self.root / "new"))

    def test_preview_never_writes(self) -> None:
        (self.root / "a").write_text("a")
        before = sorted(path.name for path in self.root.iterdir())
        for profile in scaffold.PROFILES:
            scaffold.preview(self.root, profile, list(scaffold.CAPABILITIES))
            scaffold.preview(self.root / "absent", profile, [])
        self.assertEqual(sorted(path.name for path in self.root.iterdir()), before)

    def test_empty_existing_directory_is_a_clean_target(self) -> None:
        self.assertEqual(scaffold.preview(self.root, "http", [])["status"], "PREVIEW")

    def test_hidden_files_and_partial_scaffold_need_review(self) -> None:
        for name in (".git", ".env", "package.json"):
            target = self.root / name.strip(".")
            target.mkdir()
            (target / name).write_text("x")
            self.assertEqual(scaffold.preview(target, "http", ["ci"])["status"], "REVIEW_EXISTING")

    def test_parent_segments_are_refused_before_link_resolution(self) -> None:
        (self.root / "app").mkdir()
        with self.assertRaises(ValueError):
            scaffold.preview(self.root / "app" / ".." / "other", "cli", [])
        result = scaffold.preview(self.root / "other", "cli", [])
        self.assertEqual(Path(result["target"]), (self.root / "other").resolve())

    def test_unknown_profile_and_capability_are_refused(self) -> None:
        for profile, capabilities in (("desktop", []), ("cli", ["database", "nope"])):
            with self.assertRaises(ValueError):
                scaffold.preview(self.root, profile, capabilities)

    def test_links_are_refused(self) -> None:
        target = self.root / "real"
        target.mkdir()
        link = self.root / "link"
        try:
            os.symlink(target, link, target_is_directory=True)
        except OSError:
            link.mkdir()
            with mock.patch.object(type(link), "is_symlink", lambda path: path.name == "link"):
                with self.assertRaisesRegex(ValueError, "linked target"):
                    scaffold.preview(link, "cli", [])
        else:
            with self.assertRaisesRegex(ValueError, "linked target"):
                scaffold.preview(link, "cli", [])

    def test_junctions_are_refused(self) -> None:
        if not hasattr(Path, "is_junction"):
            self.skipTest("Path.is_junction needs Python 3.12")
        with mock.patch.object(type(self.root), "is_junction", lambda path: True):
            with self.assertRaisesRegex(ValueError, "linked target"):
                scaffold.preview(self.root, "cli", [])


if __name__ == "__main__":
    unittest.main()
