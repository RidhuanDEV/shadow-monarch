"""The question menu stays complete and the IDDS checker flags only what it should."""

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shadow-prompt" / "scripts"))
sys.path.insert(0, str(ROOT / "shadow-idds" / "scripts"))
import idds_check  # noqa: E402
import prompt_menu  # noqa: E402

QUESTIONS = prompt_menu.parse(prompt_menu.MENU.read_text(encoding="utf-8"))
SKILLS = {path.parent.name for path in ROOT.glob("*/SKILL.md")}


class MenuTests(unittest.TestCase):
    def test_every_skill_is_reachable_and_every_link_resolves(self):
        self.assertEqual([], prompt_menu.problems(QUESTIONS, SKILLS))

    def test_every_path_ends_and_loads_only_real_skills(self):
        seen, paths, stack = set(), 0, [[]]
        while stack:
            answers = stack.pop()
            result = prompt_menu.walk(QUESTIONS, answers)
            if result["done"]:
                paths += 1
                seen.update(result["load"])
                continue
            stack.extend(answers + [str(n)] for n in range(1, len(result["question"]["options"]) + 1))
        self.assertGreater(paths, 60)
        self.assertEqual(SKILLS - {"shadow-prompt"}, seen)

    def test_government_component_with_login_loads_the_exact_list(self):
        result = prompt_menu.walk(QUESTIONS, ["1", "1", "2", "1", "1"])
        self.assertEqual(["shadow-frontend", "antislop-ui", "modern-web-guidance", "shadow-idds", "shadow-auth"],
                         result["load"])
        self.assertTrue(result["done"])

    def test_multi_answer_adds_up_without_duplicates(self):
        result = prompt_menu.walk(QUESTIONS, ["2", "1", "2", "1", "1,2,3"])
        self.assertEqual(len(result["load"]), len(set(result["load"])))
        self.assertIn("shadow-concurrency", result["load"])
        self.assertIn("shadow-privacy", result["load"])

    def test_references_resolve_and_are_returned_with_a_brief(self):
        result = prompt_menu.walk(QUESTIONS, ["2", "4", "3", "4", "1", "4"])
        self.assertTrue(result["done"])
        self.assertEqual(["shadow-ai-eng", "shadow-search", "shadow-eval"], result["load"][:3])
        self.assertEqual(1, len(result["references"]))
        self.assertTrue(result["references"][0].startswith("shadow-ai-eng/references/16-"))
        self.assertTrue(len(result["brief"]) >= 5)

    def test_every_layered_reference_is_reachable(self):
        for name in sorted((ROOT / "shadow-ai-eng" / "references").glob("*.md")):
            with self.subTest(reference=name.name):
                self.assertFalse([p for p in prompt_menu.problems(QUESTIONS, SKILLS) if name.name in p])

    def test_bad_answers_are_rejected(self):
        for answers in (["9"], ["0"], ["x"], ["1,2"], ["3", "1", "1", "1"]):
            with self.assertRaises(ValueError, msg=answers):
                prompt_menu.walk(QUESTIONS, answers)

    def test_broken_menus_are_reported(self):
        broken = prompt_menu.parse("## Q1 | single | a?\n- x | next: NOPE\n- y | load: ghost | next: Q1\n")
        report = " ".join(prompt_menu.problems(broken, {"real"}))
        for fragment in ("missing question NOPE", "loop", "unknown skill ghost", "not on any path: real"):
            self.assertIn(fragment, report)


class IddsCheckTests(unittest.TestCase):
    def scan(self, source, deps=("@idds/react",), name="App.tsx"):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "package.json").write_text(json.dumps({"dependencies": {d: "1" for d in deps}}), encoding="utf-8")
            (root / name).write_text(source, encoding="utf-8")
            return sorted(item["rule"] for item in idds_check.scan(root))

    def test_flags(self):
        theme = "setBrandTheme('panrb');\n"
        cases = {
            "<button onClick={() => save()}>x</button>": ["raw-button"],
            "<input type=\"text\" />": ["raw-input"],
            "<select><option/></select>": ["raw-select"],
            "const s = { color: '#1a2b3c' };": ["hex-colour"],
            "<div className=\"text-[#ff0000]\" />": ["hex-colour"],
            "window.confirm('hapus?')": ["browser-dialog"],
            "alert('x')": ["browser-dialog"],
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(expected, self.scan(theme + source))

    def test_stays_quiet(self):
        theme = "setBrandTheme('bkn');\n"
        for source in ("<Button>Simpan</Button>", "<input type=\"file\" accept=\".pdf\" />",
                       "<a href=\"#faq\">FAQ</a>", "<a href=\"#add\">x</a>", "// <button> lama, '#fff'",
                       "/* window.alert('x') */", "dialog.alert('x'); showAlert('y')", "const id = '#section-2';",
                       "const url = 'https://x.go.id/#abc-def';"):
            with self.subTest(source=source):
                self.assertEqual([], self.scan(theme + source))

    def test_spaced_label_needs_an_id(self):
        theme = "setBrandTheme('panrb');\n"
        bad = '<PasswordInput label="Kata sandi" onChange={(v) => set(v)} status={x ? "error" : "neutral"} />'
        self.assertEqual(["field-without-id"], self.scan(theme + bad))
        for fine in ('<PasswordInput label="Kata sandi" onChange={(v) => set(v)} id="kata-sandi" />',
                     '<TextField label="Email" onChange={(v) => set(v)} />',
                     '<TextField label={t("nama lengkap")} />'):
            with self.subTest(source=fine):
                self.assertEqual([], self.scan(theme + fine))

    def test_project_level_findings(self):
        self.assertEqual(["package-missing"], self.scan("x", deps=("react",)))
        self.assertEqual(["theme-not-set"], self.scan("x"))
        self.assertEqual([], self.scan("x", deps=("@idds/vue",)))

    def test_bad_folder_exits_two(self):
        self.assertEqual(2, idds_check.main([str(ROOT / "no-such-folder")]))


if __name__ == "__main__":
    unittest.main()
