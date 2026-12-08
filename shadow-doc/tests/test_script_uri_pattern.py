"""The script-URI check must catch real URIs and leave prose that only mentions the language or scheme."""

from __future__ import annotations

from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import reference_verifier  # noqa: E402

PATTERN = dict(reference_verifier.TEXT_DANGEROUS_PATTERNS)["javascript: or vbscript: URI"]


class ScriptUriPatternTests(unittest.TestCase):
    def test_real_script_uris_are_caught(self):
        for sample in (
            "javascript:alert(1)", "[x](javascript:fetch('//e'))", "[x]( javascript: alert(1))",
            '<a href="javascript: void(0)">', "<img src=vbscript:msgbox>", "JAVASCRIPT:document.cookie",
            "data:text/html,<h1>x</h1>", "data:text/html;base64,PHNjcmlwdD4=", '<form action="javascript:go()">',
        ):
            with self.subTest(sample=sample):
                self.assertRegex(sample, PATTERN)

    def test_prose_mentions_are_not_uris(self):
        for sample in (
            "ship Hermes bytecode rather than raw JavaScript:", "**JavaScript:** the language", "## JavaScript: the basics",
            "including executable `javascript:` or `data:` destinations", "Block 'javascript:' URLs.", "| javascript: | blocked |",
        ):
            with self.subTest(sample=sample):
                self.assertNotRegex(sample, PATTERN)


if __name__ == "__main__":
    unittest.main()
