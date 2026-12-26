"""Unit tests for shadow-design/scripts/figcraft_baseline_check.py."""

from __future__ import annotations

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile

SCRIPT_DIR = Path(__file__).resolve().parents[1] / "shadow-design" / "scripts"
sys.path.insert(0, str(SCRIPT_DIR))
import figcraft_baseline_check as fbc  # noqa: E402


def _write_figcraft_zip(path: Path, doc: dict[str, object]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("document.json", json.dumps(doc))


def _run_cli(argv: list[str]) -> tuple[int, str, str]:
    out = io.StringIO()
    err = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = fbc.main(argv)
    return code, out.getvalue(), err.getvalue()


class FigcraftBaselineCheckTests(unittest.TestCase):
    def test_passing_figcraft_baseline_and_html_bundle(self) -> None:
        doc = {
            "pages": [1, 2],
            "variables": {
                "collections": [
                    {
                        "id": "VariableCollectionId:1",
                        "name": "Foundations",
                        "modes": [
                            {"id": "m1", "name": "Light"},
                            {"id": "m2", "name": "Dark"},
                        ],
                    }
                ],
                "variables": [
                    {"id": "VariableID:1", "name": "color/page", "resolvedType": "color"}
                ],
            },
            "nodes": {
                "1": {"id": 1, "name": "00 Components", "type": "page", "children": [10]},
                "2": {
                    "id": 2,
                    "name": "01 Prototype",
                    "type": "page",
                    "children": [20, 30, 40],
                    "flows": [{"name": "Main Flow", "start": 20}],
                },
                "10": {"id": 10, "name": "Button", "type": "component", "children": []},
                "20": {
                    "id": 20,
                    "name": "Desktop Login",
                    "type": "frame",
                    "width": 1440,
                    "height": 860,
                    "bound": {"fill": "VariableID:1"},
                    "children": [21],
                },
                "21": {
                    "id": 21,
                    "name": "Login Button Instance",
                    "type": {"type": "instance", "component": 10},
                    "interactions": [
                        {"trigger": {"type": "onClick"}, "actions": [{"type": "navigate", "dest": 30}]}
                    ],
                    "children": [],
                },
                "30": {
                    "id": 30,
                    "name": "Desktop Kanban",
                    "type": "frame",
                    "width": 1440,
                    "height": 860,
                    "bound": {"fill": "VariableID:1"},
                    "children": [31],
                },
                "31": {
                    "id": 31,
                    "name": "Back Trigger",
                    "type": "frame",
                    "interactions": [
                        {"trigger": {"type": "onClick"}, "actions": [{"type": "navigate", "dest": 40}]}
                    ],
                    "children": [],
                },
                "40": {
                    "id": 40,
                    "name": "Mobile Kanban",
                    "type": "frame",
                    "width": 390,
                    "height": 844,
                    "children": [],
                },
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fig = root / "baseline.figcraft"
            html = root / "prototype.html"
            _write_figcraft_zip(fig, doc)
            html.write_text("<html><body>prototype</body></html>", encoding="utf-8")

            code, out, err = _run_cli([str(fig), "--prototype-html", str(html)])
            self.assertEqual(code, 0, err)
            report = json.loads(out)
            self.assertTrue(report["passed"])
            self.assertTrue(report["variables"]["pass"])
            self.assertTrue(report["components"]["pass"])
            self.assertEqual(report["components"]["instanceCount"], 1)
            self.assertTrue(report["mobileReflow"]["pass"])
            self.assertEqual(report["mobileReflow"]["mobileFrameCount"], 1)
            self.assertTrue(report["prototype"]["pass"])
            self.assertEqual(report["prototype"]["reachableScreenCount"], 3)
            self.assertEqual(report["prototype"]["danglingDestinations"], [])
            self.assertTrue(report["prototypeHtml"]["pass"])

    def test_failing_figcraft_flags_missing_gates_and_dangling_dest(self) -> None:
        doc = {
            "pages": [1],
            "variables": {"collections": [], "variables": []},
            "nodes": {
                "1": {"id": 1, "name": "01 Board", "type": "page", "children": [10], "flows": []},
                "10": {
                    "id": 10,
                    "name": "Frame 1",
                    "type": "frame",
                    "width": 1440,
                    "height": 900,
                    "children": [11],
                },
                "11": {
                    "id": 11,
                    "name": "Broken Link",
                    "type": "frame",
                    "interactions": [
                        {"trigger": {"type": "onClick"}, "actions": [{"type": "navigate", "dest": 9999}]}
                    ],
                    "children": [],
                },
            },
        }
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fig = root / "incomplete.figcraft"
            _write_figcraft_zip(fig, doc)

            code, out, err = _run_cli([str(fig), "--prototype-html", str(root / "missing.html")])
            self.assertEqual(code, 1, err)
            report = json.loads(out)
            self.assertFalse(report["passed"])
            self.assertFalse(report["variables"]["pass"])
            self.assertFalse(report["components"]["pass"])
            self.assertFalse(report["mobileReflow"]["pass"])
            self.assertFalse(report["prototype"]["pass"])
            self.assertEqual(len(report["prototype"]["danglingDestinations"]), 1)
            self.assertEqual(report["prototype"]["danglingDestinations"][0]["destId"], "9999")
            self.assertFalse(report["prototypeHtml"]["pass"])
            self.assertEqual(report["namingHygiene"]["defaultLayerNameCount"], 1)

            warn_code, _wout, _werr = _run_cli([str(fig), "--warn-only"])
            self.assertEqual(warn_code, 0)


if __name__ == "__main__":
    unittest.main()
