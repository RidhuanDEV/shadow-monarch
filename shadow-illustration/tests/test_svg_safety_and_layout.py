from __future__ import annotations

import contextlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ElementTree
from pathlib import Path
from unittest import mock
from xml.parsers.expat import ExpatError

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import build_stack_diagram as bsd
import inspect_static_svg as static
import verify_fixtures

SHAPE = '<circle r="2"/>'


def svg(body: str = SHAPE, viewbox: str = "0 0 10 20", extra: str = "") -> bytes:
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{viewbox}"{extra}>{body}</svg>'.encode()


class StaticProfileTests(unittest.TestCase):
    def rejected(self, source: bytes, text: str | None = None) -> None:
        with self.assertRaises((ValueError, ExpatError)) as caught:
            static.inspect(source)
        if text:
            self.assertIn(text, str(caught.exception))

    def test_accepted_documents(self) -> None:
        self.assertEqual(static.inspect(svg()), ((0, 0, 10, 20), 1))
        self.assertEqual(static.inspect(svg("<g><g>" + SHAPE * 2 + "</g></g><title>T</title><desc>D</desc>")), ((0, 0, 10, 20), 2))
        for paint in ("none", "currentColor", "transparent", "#abc", "#abcd", "#AABBCC", "#aabbccdd"):
            static.inspect(svg(f'<circle r="1" fill="{paint}" stroke="{paint}"/>'))

    def test_paint_must_be_literal(self) -> None:
        for paint in ("red", "#ab", "#abcde", "#abcdef0", "#ggg", "url(#a)", "var(--x)", ""):
            for attribute in ("fill", "stroke"):
                with self.subTest(paint=paint, attribute=attribute):
                    self.rejected(svg(f'<circle r="1" {attribute}="{paint}"/>'), "literal color")

    def test_viewbox(self) -> None:
        for value in ("", "0 0 10", "0 0 10 10 10", "0 0 0 1", "0 0 1 0", "0 0 -1 1", "0 0 1 -1", "0 0 1e999 1", "a b c d"):
            with self.subTest(value=value):
                self.rejected(svg(viewbox=value))
        self.assertEqual(static.inspect(svg(viewbox="-1,-2,.5,0.25"))[0], (-1, -2, 0.5, 0.25))

    def test_structure(self) -> None:
        for body, text in (("<svg viewBox='0 0 1 1'/>" + SHAPE, "nesting"), ("<circle><circle/></circle>", "nesting"), ("<title><g/></title>" + SHAPE, "nesting"),
                           ("loose text" + SHAPE, "only title"), ("<g>text</g>" + SHAPE, "only title"), ("", "at least one shape"), ("<g/>", "at least one shape"),
                           ('<circle id=""/>', "ids must"), ('<g id="a"/><circle id="a"/>', "ids must"), ('<circle style="x"/>', "attribute outside"),
                           ("<text>x</text>", "element outside"), ("<script/>", "element outside")):
            with self.subTest(body=body):
                self.rejected(svg(body), text)
        self.rejected(b'<g xmlns="http://www.w3.org/2000/svg"><circle/></g>', "root must be")
        self.rejected(b"<svg viewBox='0 0 1 1'><circle/></svg>", "element outside")
        self.rejected(b"<?xml-stylesheet href='x'?>" + svg(), "processing instructions")
        self.rejected(b"<!DOCTYPE svg>" + svg(), "processing instructions")
        self.rejected(svg() + b"<g/>")

    def test_size_limit_is_inclusive(self) -> None:
        self.rejected(b"", "between 1")
        source = svg()
        exact = source + b" " * (static.MAX_BYTES - len(source))
        static.inspect(exact)
        self.rejected(exact + b" ", "between 1")

    def test_cli(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "x.svg"
            for data, args, code in ((svg(), [], 0), (svg(), ["--viewbox", "0", "0", "10", "20"], 0), (svg(), ["--viewbox", "0", "0", "10", "21"], 1),
                                     (b"<svg>", [], 1), (svg() + b" " * static.MAX_BYTES, [], 1)):
                path.write_bytes(data)
                output = io.StringIO()
                with mock.patch.object(sys, "argv", ["x", str(path), *args]), contextlib.redirect_stdout(output):
                    self.assertEqual(static.main(), code)
                report = json.loads(output.getvalue())
                self.assertEqual(report["status"], "FAIL" if code else "PASS")
                if not code:
                    self.assertEqual((report["shapes"], report["visual"], report["runtime"]), (1, "NOT_RUN", "NOT_RUN"))
            with mock.patch.object(sys, "argv", ["x", str(Path(work) / "absent.svg")]), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(static.main(), 1)

    def test_shipped_fixtures_and_fixture_runner(self) -> None:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            verify_fixtures.main()
        self.assertEqual(len(re.findall(r"^PASS accept", output.getvalue(), re.M)), 3)
        self.assertEqual(len(re.findall(r"^PASS reject", output.getvalue(), re.M)), 18)

    def test_fixture_runner_fails_when_the_inspector_is_wrong(self) -> None:
        for broken in (lambda source: ((0, 0, 1, 1), 1), static.inspect):
            replacement = broken if broken is not static.inspect else (
                lambda source: static.inspect(source) if b"title>" in source or b"abc8" in source else ((0, 0, 1, 1), 1))
            with mock.patch.object(verify_fixtures, "inspect", replacement), contextlib.redirect_stdout(io.StringIO()):
                with self.assertRaises(AssertionError):
                    verify_fixtures.main()
        for payload in ("{}", "[1]", '[["a"]]', '[["a", 1]]'):
            with tempfile.TemporaryDirectory() as work:
                for source in (ROOT / "fixtures").glob("*.svg"):
                    (Path(work) / source.name).write_bytes(source.read_bytes())
                (Path(work) / "negative-cases.json").write_text(payload, encoding="utf-8")
                with mock.patch.object(verify_fixtures, "FIXTURES", Path(work)), contextlib.redirect_stdout(io.StringIO()):
                    with self.assertRaises(ValueError):
                        verify_fixtures.main()


def spec(**changes: object) -> dict:
    base = {"nodes": [{"id": "a", "label": "Alpha", "x": 64, "y": 140}, {"id": "b", "label": "Beta Core", "x": 464, "y": 140}],
            "edges": [{"from": "a", "to": "b", "kind": "primary", "label": "HTTPS"}]}
    return {**base, **changes}


class IconSafetyTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.icons = Path(temp.name) / "icons"
        self.icons.mkdir()

    def load(self, text: str, name: str = "logo") -> str | None:
        (self.icons / f"{name}.svg").write_text(text, encoding="utf-8")
        return bsd._load_safe_local_svg(self.icons, name)

    def test_local_references_are_allowed(self) -> None:
        for body in ('<use href="#a"/>', "<use xlink:href='#a'/>", '<use href = "#a"/>', '<rect fill="url(#g)"/>', "<rect fill='url( \"#g\" )'/>", "<path d='M0 0'/>"):
            with self.subTest(body=body):
                self.assertIsNotNone(self.load(f"<svg>{body}</svg>"))

    def test_active_and_external_content_is_rejected(self) -> None:
        for body in ("<script/>", "<ScRipt>", "<foreignObject/>", "<iframe/>", "<object/>", "<embed/>", "<rect onload='x'/>", "<a x='javascript:1'/>",
                     '<image href="https://e.x/a"/>', '<image href="//e.x/a"/>', '<image href=" //e.x/a"/>', '<image xlink:href="data:image/png,x"/>', '<use href="other.svg#a"/>',
                     '<image src="//e.x/a"/>', "<rect fill='url(//e.x)'/>", "<rect fill='url( https://e.x)'/>", "<style>@import 'x'</style>", "<!ENTITY x>", "<!DOCTYPE svg>"):
            with self.subTest(body=body), self.assertRaisesRegex(ValueError, "Unsafe active"):
                self.load(f"<svg>{body}</svg>")
        with self.assertRaisesRegex(ValueError, "Unsafe active"):
            self.load("<html/>")

    def test_names_size_and_containment(self) -> None:
        for name in ("../x", "a/b", "", "-a", "a" * 65, "a.svg"):
            with self.assertRaisesRegex(ValueError, "Unsafe icon name"):
                bsd._load_safe_local_svg(self.icons, name)
        self.assertIsNone(bsd._load_safe_local_svg(self.icons, "absent"))
        limit = 128 * 1024
        text = "<svg></svg>"
        self.assertIsNotNone(self.load(text + " " * (limit - len(text))))
        with self.assertRaisesRegex(ValueError, "128 KB"):
            self.load(text + " " * (limit - len(text) + 1))
        (self.icons / "folder.svg").mkdir()
        with self.assertRaisesRegex(ValueError, "non-regular"):
            bsd._load_safe_local_svg(self.icons, "folder")
        with mock.patch.object(bsd, "_is_link", return_value=True), self.assertRaisesRegex(ValueError, "Symlink"):
            self.load(text)

    def test_resolution_order(self) -> None:
        self.load("<svg viewBox='0 0 1 1'/>", "go")
        self.assertEqual(bsd._resolve_icon_svg("go", "L", self.icons)[1], "local-svg")
        for icon, source in (("Go", "brand"), ("server", "builtin"), ("unknown", "monogram"), ("", "monogram")):
            self.assertEqual(bsd._resolve_icon_svg(icon, "L", None)[1], source)
        self.assertEqual(bsd._resolve_icon_svg("absent", "L", self.icons)[1], "monogram")
        with self.assertRaises(ValueError):
            bsd._resolve_icon_svg("../x", "L", None)

    def test_monograms(self) -> None:
        for label, letters in (("Billing Ledger", "BL"), ("redis", "RE"), ("--", "??"), ("", "??"), ("a b c", "AB")):
            self.assertIn(f">{letters}<", bsd._monogram_svg(label))


class GeometryTests(unittest.TestCase):
    def test_ports(self) -> None:
        node = {"x": 10, "y": 20}
        for port, point in (("right", (69, 48)), ("left", (7, 48)), ("top", (38, 17)), ("bottom", (38, 112)), ("center", (38, 48))):
            self.assertEqual(bsd._port_coords(node, port), point)

    def test_segment_collision_edges_are_inclusive(self) -> None:
        box = (10, 10, 20, 20)
        for segment, hit in (((0, 10, 30, 10), True), ((0, 20, 30, 20), True), ((0, 9, 30, 9), False), ((0, 21, 30, 21), False),
                             ((0, 15, 10, 15), True), ((20, 15, 30, 15), True), ((0, 15, 9, 15), False), ((21, 15, 30, 15), False), ((30, 15, 0, 15), True),
                             ((10, 0, 10, 30), True), ((20, 0, 20, 30), True), ((9, 0, 9, 30), False), ((21, 0, 21, 30), False),
                             ((15, 0, 15, 10), True), ((15, 20, 15, 30), True), ((15, 0, 15, 9), False), ((15, 21, 15, 30), False), ((0, 0, 30, 30), False)):
            with self.subTest(segment=segment):
                self.assertEqual(bsd._segment_hits_box(*segment, box), hit)

    def test_polylines(self) -> None:
        self.assertEqual(bsd._rounded_polyline_path([(0, 0), (0.2, 0.2)]), "")
        self.assertEqual(bsd._rounded_polyline_path([(0, 0), (9, 0)]), "M 0.0 0.0 L 9.0 0.0")
        self.assertEqual(bsd._rounded_polyline_path([(0, 0), (0, 0.6), (9, 0)]), "M 0.0 0.0 L 0.0 0.6 L 9.0 0.0")
        self.assertEqual(bsd._rounded_polyline_path([(0, 0), (100, 0), (100, 100)]), "M 0.0 0.0 L 92.0 0.0 Q 100.0 0.0 100.0 8.0 L 100.0 100.0")
        self.assertIn("Q 4.4 0.0", bsd._rounded_polyline_path([(0, 0), (4.4, 0), (4.4, 100)]))

    def route(self, start: tuple, end: tuple, others: tuple = (), **edge: object) -> str:
        nodes = {"a": {"x": start[0], "y": start[1]}, "b": {"x": end[0], "y": end[1]}}
        nodes |= {f"n{i}": {"x": x, "y": y} for i, (x, y) in enumerate(others)}
        return bsd._orthogonal_route({"from": "a", "to": "b", **edge}, nodes)[0]

    def test_default_ports_follow_direction(self) -> None:
        for end, first, last in (((300, 0), "M 59.0 28.0", "L 297.0 28.0"), ((-300, 0), "M -3.0 28.0", "L -241.0 28.0"),
                                 ((0, 300), "M 28.0 92.0", "L 28.0 297.0"), ((0, -300), "M 28.0 -3.0", "L 28.0 -208.0")):
            path = self.route((0, 0), end)
            self.assertTrue(path.startswith(first) and path.endswith(last), path)

    def test_explicit_ports_and_waypoints(self) -> None:
        self.assertTrue(self.route((0, 0), (300, 300), fromPort="right", toPort="top").startswith("M 59.0 28.0"))
        self.assertTrue(self.route((0, 0), (300, 300), fromPort="bottom", toPort="left").startswith("M 28.0 92.0"))
        self.assertIn("200.0 150.0", self.route((0, 0), (300, 0), waypoints=[[200, 28], [200, 150]]))

    def test_obstacles_are_avoided_only_when_hit(self) -> None:
        straight = self.route((0, 300), (600, 300))
        self.assertEqual(self.route((0, 300), (600, 300), ((300, 500),)), straight)
        detour = self.route((0, 300), (600, 300), ((300, 300),))
        self.assertIn("272.0", detour)  # 300 - 10 - 18: above the obstacle
        low = self.route((0, 100), (600, 100), ((300, 100),))
        self.assertIn("216.0", low)  # the header leaves no room above, so it goes below: 100 + 104 - 4 + 16
        backwards = self.route((600, 300), (0, 300), ((300, 300),))
        self.assertTrue(backwards.startswith("M 597.0") and "272.0" in backwards)

    def test_label_sits_on_the_longest_segment(self) -> None:
        nodes = {"a": {"x": 0, "y": 0}, "b": {"x": 600, "y": 40}}
        _, x, y = bsd._orthogonal_route({"from": "a", "to": "b", "waypoints": [[100, 28], [100, 68]]}, nodes)
        self.assertEqual((x, y), (348.5, 61.0))


class DocumentTests(unittest.TestCase):
    def test_invalid_specs(self) -> None:
        node = {"id": "a", "x": 0, "y": 0}
        for bad in ([], {}, {"nodes": []}, {"nodes": {}}, {"nodes": [{"id": "a b", "x": 0, "y": 0}]}, {"nodes": [{"id": 1, "x": 0, "y": 0}]}, {"nodes": [node, node]},
                    {"nodes": [node], "edges": [{"from": "a", "to": "z"}]}, {"nodes": [node], "edges": [{"from": "z", "to": "a"}]},
                    {"nodes": [node], "edges": [{"from": "a", "to": "a", "kind": "magic"}]}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                bsd._validate_spec(bad)

    def test_canvas_grows_with_content(self) -> None:
        self.assertEqual(bsd._validate_spec({"nodes": [{"id": "a", "x": 0, "y": 0}]}), (680, 360))
        self.assertEqual(bsd._validate_spec({"nodes": [{"id": "a", "x": 1000, "y": 500}]}), (1176, 688))
        self.assertEqual(bsd._validate_spec({"nodes": [{"id": "a", "x": 0, "y": 0}], "groups": [{"x": 900, "y": 400, "w": 100, "h": 100}]}), (1040, 576))

    def test_output_is_well_formed_and_escaped_in_both_themes(self) -> None:
        evil = '<script>alert("x")</script>'
        document = spec(title=evil, kicker=evil, subtitle=evil, groups=[{"label": evil, "x": 1, "y": 1, "w": 9, "h": 9}])
        document["nodes"][0].update(label=evil, role=evil)
        document["edges"][0]["label"] = evil
        for theme in ("light", "dark"):
            rendered = bsd.build_svg(document, theme=theme)
            ElementTree.fromstring(rendered)
            self.assertNotIn("<script", rendered.lower())
        self.assertEqual(bsd.build_html(document).lower().count("<script"), 1)

    def test_theme_edge_and_group_styles(self) -> None:
        light, dark = bsd.build_svg(spec()), bsd.build_svg(spec(), theme="dark")
        self.assertIn('fill="#F7F6F2"', light)
        self.assertIn('fill="#0C1018"', dark)
        for kind, width, dashed, marker in (("primary", "2.1", False, "arrow-primary"), ("internal", "1.5", False, "arrow-neutral"), ("deploy", "1.5", True, "arrow-neutral")):
            document = spec()
            document["edges"][0]["kind"] = kind
            path = re.search(r'<path d="[^"]*" fill="none"[^>]*marker-end[^>]*>', bsd.build_svg(document)).group(0)
            self.assertIn(f'stroke-width="{width}"', path)
            self.assertEqual("stroke-dasharray" in path, dashed)
            self.assertIn(marker, path)
        del document["edges"][0]["label"]
        self.assertNotIn("HTTPS", bsd.build_svg(document))
        for style, dashed in (("dashed", True), ("solid", False), (None, True)):
            group = {"label": "Zone", "x": 1, "y": 1, "w": 9, "h": 9, **({"style": style} if style else {})}
            rect = re.search(r'<g id="groups">\s*<rect[^>]*>', bsd.build_svg(spec(groups=[group]))).group(0)
            self.assertEqual("stroke-dasharray" in rect, dashed)

    def test_tiles(self) -> None:
        def tile(**node: object) -> str:
            document = spec(edges=[], nodes=[{"id": "a", "label": "Alpha", "x": 0, "y": 100, **node}])
            return re.search(r'<g id="node-a">.*?</g>', bsd.build_svg(document, theme=str(node.pop("theme", "light"))), re.S).group(0)

        self.assertNotIn("tile-shadow", tile(tile="bare"))
        self.assertIn("#182235", tile(tile="dark"))
        self.assertIn('fill="#FFFFFF"', tile(icon="server", tile="white"))
        self.assertIn('stroke="#0F172A"', tile(icon="server"))
        self.assertNotIn('stroke="#0F172A" stroke-width="1.8"', tile(icon="redis"))

    def test_cli_writes_the_requested_format(self) -> None:
        with tempfile.TemporaryDirectory() as work:
            source, target = Path(work) / "s.json", Path(work) / "deep" / "out"
            source.write_text(json.dumps(spec()), encoding="utf-8-sig")
            for args, start in (([], "<!doctype html>"), (["--format", "svg"], "<svg"), (["--format", "svg", "--theme", "dark"], "<svg")):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(bsd.main([str(source), "--out", str(target), *args]), 0)
                text = target.read_text(encoding="utf-8")
                self.assertTrue(text.startswith(start))
                self.assertEqual(json.loads(output.getvalue())["bytes"], len(text.encode()))
            for args in ([], [str(source)], ["--out", str(target)]):
                with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
                    bsd.main(args)
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(bsd.main(["--self-test"]), 0)
            self.assertIs(json.loads(output.getvalue())["offline_only"], True)


class PixelArtOutputTests(unittest.TestCase):
    def test_sheet_is_rgba_with_transparency_and_matches_its_atlas(self) -> None:
        import struct
        import zlib
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(["node", str(SCRIPTS / "pixelfx_engine.mjs"), "render", "fire/torch", "--sheet", "--out", work], check=True, capture_output=True)
            sheet = next(Path(work).rglob("torch.png")).read_bytes()
            atlas = json.loads(next(Path(work).rglob("torch.json")).read_text(encoding="utf-8"))
        width, height, depth, colour = struct.unpack(">IIBB", sheet[16:26])
        self.assertEqual((depth, colour), (8, 6))
        self.assertEqual(atlas["meta"]["size"], {"w": width, "h": height})
        data, offset = b"", 8
        while offset < len(sheet):
            length, kind = struct.unpack(">I4s", sheet[offset:offset + 8])
            data += sheet[offset + 8:offset + 8 + length] if kind == b"IDAT" else b""
            self.assertEqual(zlib.crc32(sheet[offset + 4:offset + 8 + length]), struct.unpack(">I", sheet[offset + 8 + length:offset + 12 + length])[0])
            offset += 12 + length
        raw = zlib.decompress(data)
        self.assertEqual(len(raw), height * (1 + width * 4))
        frames = atlas["frames"]
        for frame in (frames.values() if isinstance(frames, dict) else frames):
            box = frame["frame"]
            self.assertTrue(0 <= box["x"] and box["x"] + box["w"] <= width and 0 <= box["y"] and box["y"] + box["h"] <= height)
        rows = [raw[row * (1 + width * 4):(row + 1) * (1 + width * 4)] for row in range(height)]
        self.assertEqual({row[0] for row in rows}, {0})
        alphas = {value for row in rows for value in row[4::4]}
        self.assertIn(0, alphas)
        self.assertIn(255, alphas)


if __name__ == "__main__":
    unittest.main()
