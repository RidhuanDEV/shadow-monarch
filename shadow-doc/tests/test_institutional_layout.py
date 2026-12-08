"""The institutional DOCX layout keeps governance data, figure paths stay inside asset_root, corporate is separate."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import docx  # noqa: E402
import v2_core  # noqa: E402
import v2_renderers  # noqa: E402


def words(path: Path) -> str:
    document = docx.Document(str(path))
    parts = [p.text for p in document.paragraphs]
    parts += [c.text for t in document.tables for r in t.rows for c in r.cells]
    return "\n".join(parts).casefold()


class InstitutionalLayoutTests(unittest.TestCase):
    def render(self, **change: Any) -> str:
        doc = v2_core.create_document_from_template("BAST", "PRJ-1", "DOC-1", style_profile="institutional", owner="Pemilik X")
        doc["classification"] = "RAHASIA-UJI"
        doc.update(change)
        with tempfile.TemporaryDirectory() as folder:
            return words(v2_renderers.render_v2_to_docx(doc, Path(folder) / "x.docx"))

    def test_template_documents_keep_status_history_and_approvals(self) -> None:
        text = self.render()
        for expected in ("rahasia-uji", "riwayat revisi", "daftar distribusi dan persetujuan", "prj-1", "pemilik x", "approver", "draft"):
            self.assertIn(expected, text)

    def test_own_identity_controls_the_front_matter(self) -> None:
        hints = {"identity": [["Nama Pekerjaan", "PEKERJAAN-UJI"]]}
        text = self.render(rendering_hints=hints)
        self.assertIn("pekerjaan-uji", text)
        self.assertNotIn("riwayat revisi", text)
        self.assertIn("riwayat revisi", self.render(rendering_hints={**hints, "show_governance": True}))

    def test_every_block_kind_is_rendered(self) -> None:
        def block(kind: str, **more: Any) -> dict[str, Any]:
            return {"id": kind, "kind": kind, "source_refs": [], "trace_ids": [], **more}

        text = self.render(blocks=[
            block("heading", level=2, title="K-HEAD"), block("paragraph", body="K-PARA"), block("list", list_items=["K-LIST"]),
            block("table", table_data={"columns": ["K-COL"], "rows": [["K-CELL"]]}), block("code", body="K-CODE"), block("opaque", body="K-OPQ"),
            block("figure", figure_data={"mermaid": "K-FIG", "caption": "K-CAP"}), block("appendix", title="K-APP", body="K-APPB"),
            block("finding", title="K-FIND", finding_data={"severity": "HIGH", "criteria": "K-CRIT", "effect": "K-EFF"}),
            block("decision-matrix", title="K-DEC", decision_data={"options": [{"id": "1", "title": "K-OPT"}], "selectedOption": "K-SEL", "approvedBy": "K-BY"}),
        ])
        for expected in ("head", "para", "list", "col", "cell", "code", "opq", "fig", "cap", "app", "appb", "find", "crit", "eff", "dec", "opt", "sel", "by"):
            self.assertIn(f"k-{expected}", text)

    def test_figures_cannot_leave_the_asset_root(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "assets"
            root.mkdir()
            (root / "ok.png").write_bytes(b"x")
            (root / "note.txt").write_bytes(b"x")
            (Path(folder) / "secret.png").write_bytes(b"x")
            find = v2_renderers._resolve_figure_image
            hints = {"asset_root": str(root)}
            self.assertEqual(find(hints, "ok.png"), (root / "ok.png").resolve())
            for path in ("../secret.png", str(Path(folder) / "secret.png"), "note.txt", "missing.png", "\0.png"):
                with self.subTest(path=path):
                    self.assertIsNone(find(hints, path))


if __name__ == "__main__":
    unittest.main()
