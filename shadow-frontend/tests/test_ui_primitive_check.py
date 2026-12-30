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


def primitive_labels(source: str) -> list[str]:
    return [label for _, label in check.scan_primitive_source(source)]


def color_labels(source: str, *, is_stylesheet: bool = False) -> list[str]:
    return [label for _, label in check.scan_hardcoded_colors(source, is_stylesheet=is_stylesheet)]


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

    def test_primitive_layer_recall_unthemed_os_popups(self):
        cases = {
            "<select value={v}><option value='a'>A</option></select>": ["<select>"],
            '<input type="date" value={d} />': ['<input type="date">'],
            "<input type='datetime-local' />": ['<input type="datetime-local">'],
            '<input type="time" />': ['<input type="time">'],
            '<input type="color" />': ['<input type="color">'],
        }
        for source, expected in cases.items():
            with self.subTest(source=source):
                self.assertEqual(primitive_labels(source), expected)

    def test_primitive_layer_precision_allows_semantic_bases_and_justified_pragmas(self):
        for source in (
            "<button type='button' className='btn'>Simpan</button>",
            "<input type='text' className='input' />",
            "<input type='checkbox' className='sr-only' />",
            "<textarea className='input' />",
            "<dialog ref={ref} className='dialog'>{children}</dialog>",
            "<input type='file' accept='image/*' />",
            "{/* ui-native-ok: native OS picker explicitly requested by admin spec */}\n<input type='date' />",
            "// <select> replaced with custom combobox",
        ):
            with self.subTest(source=source):
                self.assertEqual(primitive_labels(source), [])

    def test_hardcoded_color_recall_in_css_and_components(self):
        self.assertEqual(color_labels(".btn { color: #0f5c4c; background: #fff; }", is_stylesheet=True), ["#0f5c4c", "#fff"])
        self.assertEqual(color_labels(".card { box-shadow: 0 2px 8px rgba(0, 0, 0, 0.2); }", is_stylesheet=True), ["rgba(...)"])
        self.assertEqual(color_labels(".pill { color: hsl(184, 100%, 24%); }", is_stylesheet=True), ["hsl(...)"])
        self.assertEqual(color_labels(".tag { background: oklch(0.6 0.12 190); }", is_stylesheet=True), ["oklch(...)"])
        self.assertEqual(color_labels("export const X = () => <div style={{ color: '#222831' }} />;"), ["#222831"])

    def test_hardcoded_color_precision_allows_tokens_fragments_selectors_and_pragmas(self):
        for source, is_css in (
            (".btn { color: var(--color-accent); background: var(--color-surface); }", True),
            (".overlay { background: rgb(var(--color-ink-rgb) / 0.5); }", True),
            ("#app { display: grid; }\n#cab { min-height: 100dvh; }", True),
            (".icon { clip-path: url(#abc); }", True),
            ("/* #0f5c4c deprecated */\n.btn { color: var(--color-text); }", True),
            ("/* ui-token-ok: print PDF monochrome border */\n.sheet { border-color: #111; }", True),
            ("export const Nav = () => <a href='#abc' id='deadbe'>Top</a>;", False),
            ("export const Jump = () => <a href={'#abc'} id={'cab'}>Jump</a>;", False),
            ("const url = 'https://colorhunt.co/palette/222831#abc';", False),
            ("{/* #00ADB5 documented in tokens.css */}", False),
        ):
            with self.subTest(source=source, is_css=is_css):
                self.assertEqual(color_labels(source, is_stylesheet=is_css), [])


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
                "styles/tokens.css": ":root { --color-accent: #00737a; }",
                "styles/app.css": ".btn { color: var(--color-accent); }",
                "features/a/A.tsx": "<Button />",
                "features/a/A.test.tsx": "<button style={{ color: '#ff0000' }} />",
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

    def test_tree_blocks_primitive_select_and_hardcoded_css_color(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "src"
            for relative, body in {
                "components/ui/fields.tsx": "export function Select() { return <select><option>A</option></select>; }",
                "styles/tokens.css": ":root { --color-accent: #00737a; }",
                "styles/app.css": ".badge { color: #0f5c4c; }",
                "features/board/Board.tsx": "export function Board() { return <div />; }",
            }.items():
                path = root / relative
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            code, output = self.run_check(root)
            self.assertEqual(code, 1)
            self.assertIn("components/ui/fields.tsx:1: raw unthemed OS widget <select>", output)
            self.assertIn("styles/app.css:1: hardcoded color #0f5c4c outside token file", output)


if __name__ == "__main__":
    unittest.main()
