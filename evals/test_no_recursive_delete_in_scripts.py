r"""No script in this repo may delete a tree.

On 2026-12-04 a sync script run from a Claude session wiped a user's C: drive, most plausibly through
`rm -rf "$S/c"` with an empty `$S`. Skills here therefore never delete: installers add or update with a backup,
quarantine helpers MOVE to `.trash`, vendor sync moves the old pack to `.superseded`. This test fails when a
tracked script (Python, shell, PowerShell, JS) contains a recursive delete or a mirroring delete.

Allowed: tests/evals (they assert the absence of these strings), the guard hook that lists them to deny them,
and Markdown (documentation that tells agents not to). Add a file to ALLOWED only with a reason.
"""

from __future__ import annotations

from pathlib import Path
import re
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
SIBLINGS = [ROOT.parent / "roblox-skills"]
SCRIPT_SUFFIXES = {".py", ".sh", ".ps1", ".psm1", ".js", ".mjs", ".ts", ".cmd", ".bat"}
ALLOWED = {"shadow-monarch/hooks/shadow_guard.py"}  # names the commands only to deny them
DELETE_TREE = re.compile(
    r"(?<![\w./-])(?:rm|rmdir)\s+(?:-\S+\s+)*(?:-[a-zA-Z]*[rR][a-zA-Z]*|--recursive)\b"
    r"|\bRemove-Item\b[^\n]*\s-Recurse\b|\bshutil\s*\.\s*rmtree\b|\brmtree\s*\(|\brimraf\b|\bfs\.rm(?:Sync)?\s*\([^)\n]*recursive"
    r"|\bfind\b[^\n]*\s-delete\b|\brsync\b[^\n]*\s--delete|\brobocopy\b[^\n]*\s/(?:mir|purge)\b"
    r"|(?<![\w-])(?:rd|rmdir|del|erase)\s+(?:\S+\s+)*?/s\b|\bos\.removedirs\b|\bFileUtils\.rm_rf\b",
    re.IGNORECASE,
)


def deletes_a_tree(text: str) -> list[str]:
    return [match.group(0).strip() for match in DELETE_TREE.finditer(text)]


def scripts(root: Path) -> list[Path]:
    if not (root / ".git").exists() and not root.is_dir():
        return []
    try:
        names = subprocess.run(["git", "ls-files", "-co", "--exclude-standard"], cwd=root, capture_output=True,
                               text=True, check=True).stdout.splitlines()
    except (subprocess.CalledProcessError, FileNotFoundError):
        names = [p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()]
    found = []
    for name in names:
        parts = Path(name).parts
        if "node_modules" in parts or ".installer-backup-20261206" in parts or Path(name).suffix.lower() not in SCRIPT_SUFFIXES:
            continue
        if "tests" in parts or "evals" in parts or Path(name).name.startswith("test_") or ".test." in Path(name).name:
            continue  # test files tidy their own temp folders and assert the absence of these strings
        if name in ALLOWED or (root / name).resolve() == (ROOT / "shadow-monarch" / "hooks" / "shadow_guard.py"):
            continue
        if (root / name).is_file():
            found.append(root / name)
    return found


class NoRecursiveDeleteTests(unittest.TestCase):
    def test_detector_probes(self) -> None:
        recall = ['rm -rf "$S/c"', "rm -r build", "rm --recursive x", "Remove-Item -Recurse -Force x", "shutil.rmtree(p)",
                  "rmtree (p)", "rimraf('x')", "find . -name x -delete", "rsync -a --delete a/ b/", "robocopy a b /MIR",
                  "rd /s /q build", "del /s x", "os.removedirs(p)", "ssh h 'rm -rf /var/tmp/x'", "fs.rmSync(p, { recursive: true })"]
        precision = ["rm file.txt", "rm -f a.log", "mv a b", "cp -r a b", "Remove-Item file.txt", "ls -R", "git clean -n",
                     "rsync -a a/ b/", "robocopy a b /E", "find . -name x", "os.remove(p)", "path.unlink()", "rmtree_count = 3",
                     "confirm = 1", "format(x)", "del x[0]"]
        for sample in recall:
            with self.subTest(recall=sample):
                self.assertTrue(deletes_a_tree(sample), sample)
        for sample in precision:
            with self.subTest(precision=sample):
                self.assertEqual(deletes_a_tree(sample), [], sample)

    def test_no_script_deletes_a_tree(self) -> None:
        offenders: list[str] = []
        for root in [ROOT, *SIBLINGS]:
            if not root.is_dir():
                continue
            for path in scripts(root):
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                for hit in deletes_a_tree(text):
                    offenders.append(f"{path.relative_to(root.parent).as_posix()}: {hit}")
        self.assertEqual(offenders, [], "scripts must move, never delete, trees:\n" + "\n".join(offenders[:30]))


if __name__ == "__main__":
    unittest.main()
