"""The installers sync skills additively: they add, update only older copies, and never delete or overwrite user data.

Every case runs the real install.sh / install.ps1 against a tiny throw-away checkout and a dedicated profile
(`SHADOW_PROFILE_ROOT`) inside a temporary directory, so nothing under the real home directory is touched.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory
from typing import Callable
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL_ROOTS = (".agents/skills", ".claude/skills", ".codex/skills", ".gemini/skills", ".gemini/config/skills")
BEGIN, END = "<!-- BEGIN shadow-monarch -->", "<!-- END shadow-monarch -->"


def bump(path: Path, seconds: int) -> None:
    stat = path.stat()
    os.utime(path, (stat.st_atime + seconds, stat.st_mtime + seconds))


def make_checkout(base: Path) -> Path:
    checkout = base / "checkout"
    (checkout / "shadow-monarch").mkdir(parents=True)
    (checkout / "shadow-monarch" / "SKILL.md").write_text("monarch v1", encoding="utf-8")
    (checkout / "shadow-monarch" / "GLOBAL.md").write_text("global rules v1", encoding="utf-8")
    (checkout / "shadow-api" / "references").mkdir(parents=True)
    (checkout / "shadow-api" / "SKILL.md").write_text("api v1", encoding="utf-8")
    (checkout / "shadow-api" / "references" / "guide.md").write_text("guide v1", encoding="utf-8")
    cache = checkout / "shadow-api" / "__pycache__"
    cache.mkdir()
    (cache / "x.pyc").write_bytes(b"cache")
    for script in ("install.sh", "install.ps1"):
        shutil.copyfile(ROOT / script, checkout / script)
    return checkout


class AdditiveSyncTests(unittest.TestCase):
    def run_installer(self, installer: list[str], profile_path: Callable[[Path], str], checkout: Path,
                      profile: Path, *args: str) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "SHADOW_PROFILE_ROOT": profile_path(profile)}
        for name in ("CLAUDE_CONFIG_DIR", "CODEX_HOME"):
            env.pop(name, None)
        return subprocess.run([*installer, *args], cwd=checkout, env=env, capture_output=True, text=True, timeout=180)

    def verify(self, installer: list[str], profile_path: Callable[[Path], str], dry_flag: str) -> None:
        with TemporaryDirectory(prefix="shadow sync ") as work:
            base = Path(work)
            checkout = make_checkout(base)
            profile = base / "profile"
            profile.mkdir()

            def run(*args: str) -> subprocess.CompletedProcess[str]:
                return self.run_installer(installer, profile_path, checkout, profile, *args)

            # An unrelated skill and a user-owned global instruction file exist before the first install.
            for root in SKILL_ROOTS:
                other = profile / root / "unrelated-skill"
                other.mkdir(parents=True)
                (other / "SKILL.md").write_text("keep", encoding="utf-8")
            claude_md = profile / ".claude" / "CLAUDE.md"
            claude_md.parent.mkdir(parents=True, exist_ok=True)
            claude_md.write_text("# my own rules\nnever touch me\n", encoding="utf-8")

            dry = run(dry_flag)
            self.assertEqual(dry.returncode, 0, dry.stderr or dry.stdout)
            self.assertIn("Dry run", dry.stdout)
            self.assertFalse((profile / ".skill-sync-backups").exists())
            self.assertFalse((profile / SKILL_ROOTS[0] / "shadow-api").exists(), "dry run must not install")
            self.assertEqual(claude_md.read_text(encoding="utf-8"), "# my own rules\nnever touch me\n")

            first = run()
            self.assertEqual(first.returncode, 0, first.stderr or first.stdout)
            for root in SKILL_ROOTS:
                installed = profile / root
                self.assertEqual((installed / "shadow-api" / "references" / "guide.md").read_text(encoding="utf-8"), "guide v1")
                self.assertTrue((installed / "shadow-monarch" / "SKILL.md").is_file())
                self.assertFalse((installed / "shadow-api" / "__pycache__").exists(), "caches are not copied")
                self.assertEqual((installed / "unrelated-skill" / "SKILL.md").read_text(encoding="utf-8"), "keep")
            text = claude_md.read_text(encoding="utf-8")
            self.assertIn("# my own rules\nnever touch me", text, "text outside the markers is preserved")
            self.assertIn(BEGIN, text)
            self.assertIn("global rules v1", text)
            self.assertTrue(list(claude_md.parent.glob("CLAUDE.md.bak.*")), "the instruction file is backed up first")

            # A second run changes nothing and creates no backups, including none beside the instruction files.
            instruction_backups = sorted(str(path) for path in profile.rglob("*.md.bak.*"))
            again = run()
            self.assertEqual(sorted(str(path) for path in profile.rglob("*.md.bak.*")), instruction_backups)
            self.assertNotIn("Updated shadow-monarch block", again.stdout)
            self.assertEqual(again.returncode, 0, again.stderr or again.stdout)
            self.assertIn("0 added, 0 updated", again.stdout)
            self.assertFalse((profile / ".skill-sync-backups").exists())

            # User additions survive: an extra file in a skill, and a file the checkout no longer ships.
            target = profile / SKILL_ROOTS[2] / "shadow-api"
            (target / "my-notes.md").write_text("mine", encoding="utf-8")
            (checkout / "shadow-api" / "references" / "guide.md").unlink()
            (checkout / "shadow-api" / "SKILL.md").write_text("api v2", encoding="utf-8")
            bump(checkout / "shadow-api" / "SKILL.md", 1000)

            # The user also edits a file the checkout does not change, in one root: that edit must be kept.
            edited = profile / SKILL_ROOTS[0] / "shadow-monarch" / "SKILL.md"
            edited.write_text("my edit", encoding="utf-8")
            bump(edited, 5000)
            (checkout / "shadow-monarch" / "SKILL.md").write_text("monarch v2", encoding="utf-8")
            bump(checkout / "shadow-monarch" / "SKILL.md", 100)

            updated = run()
            self.assertEqual(updated.returncode, 0, updated.stderr or updated.stdout)
            for root in SKILL_ROOTS:
                installed = profile / root
                self.assertEqual((installed / "shadow-api" / "SKILL.md").read_text(encoding="utf-8"), "api v2", "older copy is updated")
                self.assertTrue((installed / "shadow-api" / "references" / "guide.md").is_file(), "nothing is deleted")
            self.assertEqual((target / "my-notes.md").read_text(encoding="utf-8"), "mine")
            self.assertEqual(edited.read_text(encoding="utf-8"), "my edit", "a newer, edited copy is kept")
            self.assertIn("kept", updated.stdout)
            self.assertEqual((profile / SKILL_ROOTS[1] / "shadow-monarch" / "SKILL.md").read_text(encoding="utf-8"), "monarch v2")

            # Every overwritten file has its previous content saved.
            backups = [p for p in (profile / ".skill-sync-backups").rglob("SKILL.md") if p.parent.name == "shadow-api"]
            self.assertEqual(len(backups), len(SKILL_ROOTS))
            self.assertTrue(all(p.read_text(encoding="utf-8") == "api v1" for p in backups))

    def verify_links(self, installer: list[str], profile_path: Callable[[Path], str]) -> None:
        """A skill folder that is already a live link is never written through."""
        with TemporaryDirectory(prefix="shadow link ") as work:
            base = Path(work)
            checkout = make_checkout(base)
            profile = base / "profile"
            outside = base / "developer repo"
            outside.mkdir()
            (outside / "keep.txt").write_text("must survive", encoding="utf-8")
            profile.mkdir()
            link = profile / SKILL_ROOTS[4] / "shadow-api"
            link.parent.mkdir(parents=True)
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(outside), str(link))
            else:
                link.symlink_to(outside, target_is_directory=True)
            result = self.run_installer(installer, profile_path, checkout, profile)
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            self.assertEqual(sorted(p.name for p in outside.iterdir()), ["keep.txt"], "nothing was written through the link")
            self.assertEqual((outside / "keep.txt").read_text(encoding="utf-8"), "must survive")
            self.assertTrue((profile / SKILL_ROOTS[0] / "shadow-api" / "SKILL.md").is_file(), "other roots still install")

    def verify_nested_links(self, installer: list[str], profile_path: Callable[[Path], str]) -> None:
        """A directory link, or a file symlink, inside an installed skill is never written through."""
        with TemporaryDirectory(prefix="shadow nested ") as work:
            base = Path(work)
            checkout = make_checkout(base)
            profile = base / "profile"
            outside = base / "developer repo"
            outside.mkdir()
            (outside / "keep.txt").write_text("must survive", encoding="utf-8")
            victim = base / "victim.txt"
            victim.write_text("original", encoding="utf-8")
            os.utime(victim, (1, 1))  # old enough that the checkout copy would count as newer
            installed = profile / SKILL_ROOTS[4] / "shadow-api"
            installed.mkdir(parents=True)
            link = installed / "references"
            if os.name == "nt":
                import _winapi
                _winapi.CreateJunction(str(outside), str(link))
            else:
                link.symlink_to(outside, target_is_directory=True)
            file_link = installed / "SKILL.md"
            try:
                file_link.symlink_to(victim)
            except (OSError, NotImplementedError):
                file_link = None  # creating file symlinks needs a privilege on some Windows setups
            result = self.run_installer(installer, profile_path, checkout, profile)
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            self.assertEqual(sorted(p.name for p in outside.iterdir()), ["keep.txt"], "nothing was written through the directory link")
            self.assertEqual((outside / "keep.txt").read_text(encoding="utf-8"), "must survive")
            if file_link is not None:
                self.assertEqual(victim.read_text(encoding="utf-8"), "original", "nothing was written through the file symlink")

    def verify_drive_root_refused(self, installer: list[str], profile_path: Callable[[Path], str], dry_flag: str) -> None:
        if os.name != "nt":
            self.skipTest("drive roots are a Windows concern")
        with TemporaryDirectory(prefix="shadow root ") as work:
            checkout = make_checkout(Path(work))
            drive = Path(Path(work).drive + "\\")
            # --dry-run, so even a failed guard could not write anything.
            result = self.run_installer(installer, profile_path, checkout, drive, dry_flag)
            self.assertNotEqual(result.returncode, 0)
            self.assertRegex(result.stdout + result.stderr, r"(?i)drive root")

    def powershell(self) -> list[str]:
        powershell = shutil.which("powershell.exe")
        self.assertIsNotNone(powershell, "Windows PowerShell is required")
        return [str(powershell), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", "install.ps1"]

    def bash(self) -> tuple[list[str], Callable[[Path], str]]:
        if os.name != "nt":
            return ["bash", "install.sh"], str
        git = shutil.which("git")
        self.assertIsNotNone(git)
        git_path = Path(git).resolve()
        candidates = (git_path.parents[1] / "bin" / "bash.exe", git_path.parents[2] / "bin" / "bash.exe")
        bash = next((path for path in candidates if path.is_file()), None)
        if bash is None:
            self.skipTest("Git Bash is unavailable")
        return [str(bash), "install.sh"], lambda path: "/" + path.drive[0].lower() + path.as_posix()[2:]

    def test_bash_additive_sync(self) -> None:
        installer, profile_path = self.bash()
        self.verify(installer, profile_path, "--dry-run")

    @unittest.skipUnless(os.name == "nt", "Windows installer")
    def test_powershell_additive_sync(self) -> None:
        self.verify(self.powershell(), str, "-DryRun")

    def test_bash_never_writes_through_links(self) -> None:
        installer, profile_path = self.bash()
        self.verify_links(installer, profile_path)

    @unittest.skipUnless(os.name == "nt", "Windows installer")
    def test_powershell_never_writes_through_links(self) -> None:
        self.verify_links(self.powershell(), str)

    def test_bash_never_writes_through_nested_links(self) -> None:
        installer, profile_path = self.bash()
        self.verify_nested_links(installer, profile_path)

    @unittest.skipUnless(os.name == "nt", "Windows installer")
    def test_powershell_never_writes_through_nested_links(self) -> None:
        self.verify_nested_links(self.powershell(), str)

    @unittest.skipUnless(os.name == "nt", "Windows installer")
    def test_bash_refuses_a_drive_root_profile(self) -> None:
        installer, profile_path = self.bash()
        self.verify_drive_root_refused(installer, profile_path, "--dry-run")

    @unittest.skipUnless(os.name == "nt", "Windows installer")
    def test_powershell_refuses_a_drive_root_profile(self) -> None:
        self.verify_drive_root_refused(self.powershell(), str, "-DryRun")

    def test_installers_contain_no_delete_commands(self) -> None:
        """The sync must stay additive: a delete in the installers would be a regression."""
        pattern = re.compile(r"(?i)\brm\s+-|\brmdir\b|\brd\s+/s|remove-item|rmtree|\[System\.IO\.(Directory|File)\]::Delete|--delete|/mir\b")
        for name in ("install.sh", "install.ps1"):
            code = "\n".join(line for line in (ROOT / name).read_text(encoding="utf-8").splitlines() if not line.lstrip().startswith("#"))
            with self.subTest(installer=name):
                self.assertIsNone(pattern.search(code), f"{name} must never delete")


if __name__ == "__main__":
    unittest.main()
