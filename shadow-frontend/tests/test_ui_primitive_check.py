from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ui_primitive_check as check  # noqa: E402


def labels(source: str) -> list[str]:
    return [label for _, label in check.scan_source(source)]


class ScanTests(unittest.TestCase):
    def test_recall_raw_controls_and_browser_dialogs(self):
        cases = {
            "<button onClick={() => save()}>Simpan</button>": ["<button>"],
            "<select>\n  <option>a</option>\n</select>": ["<select>"],
            '<input type="date" />': ['<input type="date">'],
            "<input\n  value={name}\n  onChange={(e) => set(e.target.value > 1)}\n  type={'checkbox'}\n/>": ['<input type="checkbox">'],
            "<input value={q} />": ["<input>"],
            "<textarea rows={3} />": ["<textarea>"],
            "<dialog open>x</dialog>": ["<dialog>"],
            "if (window.confirm('Hapus?')) remove()": ["confirm()"],
            "alert('gagal')": ["alert()"],
            "const name = prompt('Nama?')": ["prompt()"],
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(labels(source), expected)

    def test_precision_components_exceptions_and_lookalikes(self):
        for source in (
            "<Button onClick={save}>Simpan</Button>",
            "<Select value={status} />\n<Dialog open />\n<Input />",
            '<input type="file" accept="image/*" />',
            "<input type='hidden' name='token' />",
            "<video controls src={url} />",
            "<a href='/x'>x</a><label htmlFor='a'>A</label><form></form>",
            "// <button> lama sudah dihapus",
            "/* window.confirm() */ const a = 1",
            "{/* <select> */}",
            "<!-- <button> -->",
            "const docs = '<button>';",
            "const confirm = useConfirm()\nawait confirm('Hapus?')",
            "import { alert } from '@/lib/toast'\nalert('ok')",
            "const { prompt } = useAssistant()\nprompt(text)",
            "toast.alert('x'); dialog.confirm(); await modal.prompt()",
            "<buttonGroup /> <selection-list />",
        ):
            with self.subTest(source=source):
                self.assertEqual(labels(source), [])

    def test_pragma_needs_a_reason_and_covers_only_the_next_line(self):
        self.assertEqual(labels("{/* ui-native-ok: iframe pembayaran */}\n<input name='card' />"), [])
        self.assertEqual(labels("<button>x</button> {/* ui-native-ok: demo */}"), [])
        self.assertEqual(labels("{/* ui-native-ok: */}\n<input />"), ["<input>"])
        self.assertEqual(labels("{/* ui-native-ok: a */}\n<div />\n<input />"), ["<input>"])

    def test_url_is_not_treated_as_a_comment(self):
        self.assertEqual(labels("const u = 'https://x.test'; return <button />"), ["<button>"])


class TreeTests(unittest.TestCase):
    def run_check(self, root: Path, *extra: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = check.main([str(root), *extra])
        return code, out.getvalue()

    def test_primitive_folder_and_tests_are_skipped_and_exit_codes_hold(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "src"
            for relative, body in {
                "components/ui/button.tsx": "<button />",
                "features/a/A.tsx": "<Button />",
                "features/a/A.test.tsx": "<button />",
                "node_modules/x/y.tsx": "<button />",
            }.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            self.assertEqual(self.run_check(root)[0], 0)
            (root / "features" / "a" / "B.vue").write_text("<template>\n<select></select>\n</template>", encoding="utf-8")
            code, output = self.run_check(root)
            self.assertEqual(code, 1)
            self.assertIn("features/a/B.vue:2: raw <select>", output)
            self.assertEqual(self.run_check(root / "components" / "ui")[0], 2)
            self.assertEqual(self.run_check(root / "missing")[0], 2)


if __name__ == "__main__":
    unittest.main()
