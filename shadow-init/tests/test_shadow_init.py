from __future__ import annotations

import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import shadow_init as init  # noqa: E402


class ShadowInitTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "app"
        self.root.mkdir()

    def write(self, relative: str, body: str | bytes):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        return path

    def run_init(self, *extra: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = init.main([str(self.root), *extra])
        return code, out.getvalue()

    def test_creates_both_files_with_an_optional_block_for_the_detected_stack(self):
        self.write("package.json", json.dumps({"dependencies": {"react": "19", "@inertiajs/react": "2"}, "devDependencies": {"vitest": "3"}}))
        self.write("composer.json", json.dumps({"require": {"laravel/framework": "^12"}}))
        self.write("node_modules/express/package.json", json.dumps({"dependencies": {"express": "5"}}))
        self.assertEqual(self.run_init()[0], 0)
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("applies only if your coding agent has the `shadow-monarch` skill", text)
        for expected in ("React", "Inertia", "Laravel", "Vitest", "`shadow-frontend`", "`lang-PHP-LARAVEL.md`", "`lang-TYPESCRIPT-NODE.md`"):
            self.assertIn(expected, text)
        for heading in ("Project Overview", "Tech Stack", "Development Rules", "Commands", "Security", "Documentation"):
            self.assertEqual(text.count(f"\n## {heading}\n"), 1, heading)
        self.assertLess(text.index("## Documentation"), text.index(init.BEGIN))
        self.assertIn("### Laravel", text)
        self.assertIn("`$request->validated()`", text)
        self.assertIn("@AGENTS.md", (self.root / "CLAUDE.md").read_text(encoding="utf-8"))
        for name in ("AGENTS.md", "CLAUDE.md", *(f"docs/{doc}" for doc in init.DOCS)):
            body = (self.root / name).read_text(encoding="utf-8")
            self.assertNotIn("Express", body)
            self.assertNotIn(str(self.root), body)
            self.assertNotIn(str(Path.home()), body)

    def test_existing_text_is_preserved_byte_for_byte_and_rerun_adds_nothing(self):
        for original in (b"# Team rules\r\n\r\nUse tabs.\r\n", b"# Rules\nno final newline", b"\xef\xbb\xbf# BOM\n", b""):
            with self.subTest(original=original):
                path = self.write("AGENTS.md", original)
                self.run_init("--only", "AGENTS.md")
                first = path.read_bytes()
                self.assertTrue(first.startswith(original))
                self.assertIn(init.BEGIN.encode(), first)
                if b"\r\n" in original:
                    self.assertNotIn(b"\n", first.replace(b"\r\n", b""))
                code, output = self.run_init("--only", "AGENTS.md")
                self.assertEqual(path.read_bytes(), first)
                self.assertIn("block already present", output)

    def test_update_replaces_only_the_block_and_saves_a_copy(self):
        path = self.write("AGENTS.md", f"# Mine\n\n{init.BEGIN}\nold\n{init.END}\n\n## After\nkeep me\n")
        self.write("go.mod", "module x\n")
        self.run_init("--only", "AGENTS.md", "--update")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Mine\n\n"))
        self.assertTrue(text.endswith("\n## After\nkeep me\n"))
        self.assertNotIn("\nold\n", text)
        self.assertIn("lang-GO.md", text)
        backups = list(self.root.glob("AGENTS.md.shadow-init-*.bak"))
        self.assertEqual(len(backups), 1)
        self.assertIn("\nold\n", backups[0].read_text(encoding="utf-8"))

    def test_damaged_markers_imports_binary_and_dry_run_change_nothing(self):
        cases = {
            "AGENTS.md": f"{init.BEGIN}\nno end\n".encode(),
            "CLAUDE.md": b"@AGENTS.md\n",
        }
        for name, body in cases.items():
            self.write(name, body)
        self.run_init("--update")
        for name, body in cases.items():
            self.assertEqual((self.root / name).read_bytes(), body)
        self.write("AGENTS.md", b"\xff\xfe\x00bad")
        self.run_init("--only", "AGENTS.md")
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), b"\xff\xfe\x00bad")
        (self.root / "AGENTS.md").write_bytes(b"x\n")
        code, output = self.run_init("--dry-run")
        self.assertEqual((self.root / "AGENTS.md").read_bytes(), b"x\n")
        self.assertIn("would add sections Project Overview", output)
        self.assertIn("add block: AGENTS.md", output)

    def test_refuses_home_drive_root_and_missing_folder(self):
        for target in (Path.home(), Path(Path.home().anchor), self.root / "missing"):
            with self.subTest(target=target):
                self.assertTrue(init.refuse_reason(target))
        self.assertEqual(init.refuse_reason(self.root), "")

    def test_only_real_profile_folders_count_as_siblings_of_home(self):
        base = self.root.parent
        for users_dir, refused in (("home", True), ("Users", True), ("srv", False)):
            with self.subTest(users_dir=users_dir):
                (base / users_dir / "me").mkdir(parents=True, exist_ok=True)
                (base / users_dir / "other").mkdir(exist_ok=True)
                with patch.object(init.Path, "home", return_value=base / users_dir / "me"):
                    self.assertEqual(bool(init.refuse_reason(base / users_dir / "other")), refused)

    def test_existing_sections_are_kept_and_only_missing_rules_are_suggested(self):
        team = (
            "# Team\n\n## 2. Security\n- Validate all user input at every boundary with a schema; never trust the client.\n"
            "- Our own rule.\n\n```md\n## Commands\n```\n"
        )
        path = self.write("AGENTS.md", team)
        self.write("requirements.txt", "fastapi\npytest\n")
        code, output = self.run_init("--only", "AGENTS.md")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith(team))
        self.assertNotIn("\n## Security\n", text)
        self.assertIn("\n## Commands\n", text[len(team):])  # a heading inside a code fence does not count
        self.assertIn("suggest for existing '## Security'", output)
        self.assertIn("pip-audit", output)
        self.assertNotIn("- Validate all user input", output.split("suggest for existing")[1])

    def test_sections_go_above_an_existing_block_which_stays_unless_update(self):
        original = f"# Old\n\n{init.BEGIN}\nold\n{init.END}\n"
        path = self.write("AGENTS.md", original)
        self.run_init("--only", "AGENTS.md")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Old\n\n## Project Overview"))
        self.assertTrue(text.endswith(f"{init.BEGIN}\nold\n{init.END}\n"))
        self.assertLess(text.index("## Tech Stack"), text.index(init.BEGIN))
        self.assertEqual(list(self.root.glob("*.bak")), [])

    def test_docs_are_created_only_when_missing_and_the_map_points_to_existing_files(self):
        self.write("docs/architecture.md", "# mine\n")
        self.write("SECURITY.md", "# policy\n")
        self.write("package.json", json.dumps({"scripts": {"dev": "vite", "test": "vitest"}, "dependencies": {"ioredis": "5"}}))
        self.write("pnpm-lock.yaml", "")
        self.write(".env.example", "DATABASE_URL=postgres://user:hunter2@db/app\nexport API_KEY=abc\n")
        self.write("compose.yaml", "services:\n  cache:\n    image: redis:7\n  db:\n    image: postgres:16\n")
        self.run_init()
        self.assertEqual((self.root / "docs/architecture.md").read_text(encoding="utf-8"), "# mine\n")
        self.assertEqual((self.root / "SECURITY.md").read_text(encoding="utf-8"), "# policy\n")
        expected = {"architecture.md", *init.DOCS} - {"ARCHITECTURE.md", "SECURITY.md"}
        self.assertEqual({path.name for path in (self.root / "docs").iterdir()}, expected)
        agents = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("`docs/architecture.md`, `docs/DEPLOYMENT.md`", agents)
        self.assertIn("`SECURITY.md`", agents)
        self.assertIn("no documentation update is needed", agents)
        self.assertIn("`pnpm dev`", agents)
        self.assertIn("Cache: Redis", agents)
        self.assertIn("### Redis", agents)
        self.assertIn("`shadow-cache`", agents)
        deployment = (self.root / "docs/DEPLOYMENT.md").read_text(encoding="utf-8")
        for expected in ("`DATABASE_URL`", "`API_KEY`", "`cache`: image `redis:7` (Redis)", "`pnpm test`"):
            self.assertIn(expected, deployment)
        for path in [*(self.root / "docs").iterdir(), self.root / "AGENTS.md"]:
            body = path.read_text(encoding="utf-8")
            self.assertIsNone(re.search(r"\{\{[A-Z_]+\}\}", body))  # no unrendered template placeholder
            self.assertNotIn("hunter2", body)
            self.assertNotIn("=abc", body)
        before = {p: p.read_bytes() for p in self.root.rglob("*.md")}
        code, output = self.run_init()
        self.assertEqual({p: p.read_bytes() for p in self.root.rglob("*.md")}, before)
        self.assertNotIn("would", output)

    def test_claude_md_imports_agents_or_carries_the_rules_alone(self):
        path = self.write("CLAUDE.md", "# Team notes\nBe brief.\n")
        self.run_init("--skip-docs")
        text = path.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# Team notes\nBe brief.\n"))
        self.assertIn("\n@AGENTS.md\n", text)
        self.assertFalse((self.root / "docs").exists())
        alone = self.root / "solo"
        alone.mkdir()
        (alone / "CLAUDE.md").write_text("# Solo\n", encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            init.main([str(alone), "--only", "CLAUDE.md"])
        solo = (alone / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertNotIn("@AGENTS.md", solo)
        self.assertIn("## Development Rules", solo)
        self.assertIn(init.BEGIN, solo)

    def test_every_rule_cites_an_existing_guide_and_every_stack_key_is_detectable(self):
        rules = init.load_rules()
        skills_root = Path(init.__file__).resolve().parents[2]
        guides = skills_root / "shadow-monarch" / "reference"
        if not guides.is_dir():
            self.skipTest("shadow-monarch is not installed beside shadow-init")
        cited = [rule for group in rules["general"].values() for rule in group]
        cited += [rule for stack in rules["stacks"].values() for key in ("development", "structure", "security") for rule in stack[key]]
        for rule in cited:
            with self.subTest(source=rule["source"]):
                name, _, heading = rule["source"].partition("#")
                path = skills_root / name if "/" in name else guides / name
                self.assertTrue(path.is_file(), path)
                if heading:
                    self.assertIn(f"\n## {heading}\n", path.read_text(encoding="utf-8"))
        labels = {entry[0] for table in (init.JS_PACKAGES, init.PHP_PACKAGES, init.PYTHON_PACKAGES, init.CARGO_CRATES,
                                         init.GO_MODULES, init.COMPOSE_IMAGES, init.MARKERS) for entry in table.values()}
        labels |= {"TypeScript", "JavaScript", "PHP", "Python", "Flutter", "Dart", "Spring Boot", "CI pipeline"}
        self.assertEqual(set(rules["stacks"]) - labels, set())
        for stack in rules["stacks"].values():
            if stack["guide"]:
                self.assertTrue((guides / stack["guide"]).is_file())
        examples = {stack["example"] for stack in rules["stacks"].values() if "example" in stack}
        self.assertEqual(examples, {path.name for path in init.SNIPPETS.iterdir()})  # none missing, none orphaned
        self.assertEqual({Path(name).suffix for name in examples} - set(init.FENCES), set())

    def test_structure_section_shows_one_compiled_example_per_language(self):
        self.write("pubspec.yaml", "name: app\ndependencies:\n  flutter:\n    sdk: flutter\n")
        self.write("go.mod", "module example.com/app\n")
        self.run_init("--only", "AGENTS.md")
        text = (self.root / "AGENTS.md").read_text(encoding="utf-8")
        section = text[text.index("## Code Readability & Structure"):text.index("## Commands")]
        self.assertIn("- Vertical spacing:", section)
        self.assertIn("### Go", section)
        self.assertIn("```go\npackage main", section)
        self.assertIn("```dart\n", section)
        self.assertEqual(section.count("```dart"), 1)
        self.assertIn("curly_braces_in_flow_control_structures", section)
        self.assertIn("80 columns at most", section)
        self.assertIn("Object-oriented by default", section)
        self.assertIn("NewMailEligibilityService(", section)
        self.assertIn("class MailEligibilityService {", section)
        self.assertLess(text.index("## Development Rules"), text.index("## Code Readability & Structure"))

    def test_every_snippet_is_object_oriented_and_fits_in_80_columns(self):
        for path in sorted(init.SNIPPETS.iterdir()):
            text = path.read_text(encoding="utf-8")
            with self.subTest(snippet=path.name):
                for number, line in enumerate(text.splitlines(), 1):
                    self.assertLessEqual(len(line.expandtabs(4)), 80, f"line {number}")
                self.assertIn("MailEligibilityService", text)
                if path.suffix == ".js":
                    continue  # JavaScript has no interface declarations; duck typing
                for name in ("ProfileRepository", "AuditLog"):
                    declared = (
                        rf"(?:interface(?: class)?|trait)\s+I?{name}\b"
                        rf"|\b{name}\s+interface\b|\b{name}\(Protocol\)"
                    )
                    self.assertRegex(text, declared)

    def test_a_new_section_lands_after_its_predecessor_without_moving_existing_text(self):
        original = (
            "# Team\n\n## Tech Stack\n- Go\n\n## Development Rules\n- Ours.\n\n### Sub\n- deeper\n\n"
            "## Commands\n- make\n\n## Project Overview\nx\n\n## Security\n- s\n\n## Documentation\n- d\n\n"
            f"{init.BEGIN}\nold\n{init.END}\n"
        )
        path = self.write("AGENTS.md", original)
        self.run_init("--only", "AGENTS.md")
        text = path.read_text(encoding="utf-8")
        start = text.index("## Code Readability & Structure")
        self.assertTrue(text[:start].endswith("### Sub\n- deeper\n\n"))
        self.assertTrue(text[start:].split("\n## ", 1)[1].startswith("Commands\n- make"))
        inserted = text[start:text.index("## Commands")]
        self.assertEqual(text.replace(inserted, "", 1), original)

    def test_every_snippet_compiles_with_the_tools_on_this_machine(self):
        import ast
        import shutil
        import subprocess
        ast.parse((init.SNIPPETS / "python.py").read_text(encoding="utf-8"))
        checks = {
            "javascript.js": ("node", ["--check"], ".mjs"),
            "go.go": ("gofmt", ["-l", "-e"], ".go"),
            "rust.rs": ("rustc", ["--edition", "2021", "-D", "warnings", "--emit=metadata", "-o", "{out}/lib.rmeta"], ".rs"),
            "ProfileCheck.java": ("javac", ["-Xlint:all", "-Werror", "-d", "{out}"], ".java"),
            "rust.rs#fmt": ("rustfmt", ["--edition", "2021", "--check", "--config", "max_width=80"], ".rs"),
            "dart.dart": ("dart", ["format", "--output=none", "--set-exit-if-changed"], ".dart"),
        }
        for name, (tool, flags, suffix) in checks.items():
            with self.subTest(snippet=name):
                if not shutil.which(tool):
                    self.skipTest(f"{tool} is not installed")
                out = self.root / f"build-{tool}-{suffix[1:]}"
                out.mkdir()
                source = out / (name if suffix == ".java" else f"snippet{suffix}")
                snippet = init.SNIPPETS / name.split("#")[0]
                source.write_bytes(snippet.read_text(encoding="utf-8").encode("utf-8"))  # LF, as gofmt expects
                args = [shutil.which(tool) or tool, *(flag.replace("{out}", str(out)) for flag in flags), str(source)]
                result = subprocess.run(args, capture_output=True, text=True, timeout=120, check=False)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.strip() if tool == "gofmt" else "", "")  # gofmt lists unformatted files

    @unittest.skipUnless(hasattr(os, "symlink"), "no symlinks")
    def test_never_writes_through_a_link(self):
        outside = self.root.parent / "outside.md"
        outside.write_text("safe\n", encoding="utf-8")
        try:
            os.symlink(outside, self.root / "AGENTS.md")
        except OSError:
            self.skipTest("symlinks need a privilege on this Windows host")
        self.run_init("--only", "AGENTS.md")
        self.assertEqual(outside.read_text(encoding="utf-8"), "safe\n")


if __name__ == "__main__":
    unittest.main()
