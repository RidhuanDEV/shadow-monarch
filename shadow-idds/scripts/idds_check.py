#!/usr/bin/env python3
"""Report-only check of a React or Vue project that should use IDDS.

Findings: IDDS package not declared, React theme never set, raw controls, literal hex colours, browser dialogs,
and IDDS text fields whose spaced label would become a broken id.
It reads source files and changes nothing. Exit 1 when there are findings, 2 on bad input.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SOURCES = {".tsx", ".jsx", ".vue", ".ts", ".js"}
MARKUP = {".tsx", ".jsx", ".vue"}
SKIP = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".output", "vendor", "public", "coverage"}
COMMENT = re.compile(r"/\*.*?\*/|<!--.*?-->|(?<![:\"'])//[^\n]*", re.DOTALL)
CONTROL = re.compile(r"<(button|input|select|textarea)(?=[\s/>])(?:[^<>{}]|\{[^{}]*\})*")
ALLOWED_INPUT = re.compile(r"""type=["'](?:file|hidden)["']""")
HEX = re.compile(r"""(?<!href=)(?<!to=)(?:["'`:\[]\s*)#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3})(?![0-9a-zA-Z_-])""")
FIELD = re.compile(r"<(?:TextField|PasswordInput|TextArea)(?=\s)")
SPACED_LABEL = re.compile(r"""\slabel=["'][^"']*\s[^"']*["']""")
ID_PROP = re.compile(r"\sid=")
DIALOG = re.compile(r"\bwindow\.(?:alert|confirm|prompt)\s*\(|(?<![\w.])(?:alert|prompt)\s*\(")


def source_files(root: Path):
    for folder, folders, names in os.walk(root):
        folders[:] = [name for name in folders if name not in SKIP]
        for name in names:
            if Path(name).suffix.lower() in SOURCES:
                yield Path(folder) / name


def tag_at(code: str, start: int) -> str:
    """The opening tag from `start`, skipping `>` characters that sit inside `{...}` expressions."""
    depth = 0
    for position in range(start, len(code)):
        char = code[position]
        depth += (char == "{") - (char == "}")
        if char == ">" and depth <= 0:
            return code[start:position]
    return code[start:]


def declared(root: Path) -> set[str]:
    manifest = json.loads((root / "package.json").read_text(encoding="utf-8-sig"))
    return {name for key in ("dependencies", "devDependencies") for name in manifest.get(key, {})}


def scan(root: Path) -> list[dict]:
    packages = declared(root)
    findings: list[dict] = []
    if not packages & {"@idds/react", "@idds/vue"}:
        findings.append({"rule": "package-missing", "file": "package.json", "line": 1})
    themed = False
    for path in source_files(root):
        text = path.read_text(encoding="utf-8-sig", errors="replace")
        # blank comments but keep line numbers
        code = COMMENT.sub(lambda match: "\n" * match[0].count("\n"), text)
        themed = themed or "setBrandTheme(" in code
        name = path.relative_to(root).as_posix()

        def add(rule: str, position: int) -> None:
            findings.append({"rule": rule, "file": name, "line": code.count("\n", 0, position) + 1})

        if path.suffix.lower() in MARKUP:
            for match in CONTROL.finditer(code):
                if match[1] != "input" or not ALLOWED_INPUT.search(match[0]):
                    add(f"raw-{match[1]}", match.start())
        if path.suffix.lower() in MARKUP and "@idds/react" in packages:
            for match in FIELD.finditer(code):
                tag = tag_at(code, match.start())
                if SPACED_LABEL.search(tag) and not ID_PROP.search(tag):
                    add("field-without-id", match.start())
        for match in HEX.finditer(code):
            add("hex-colour", match.start())
        for match in DIALOG.finditer(code):
            add("browser-dialog", match.start())
    if "@idds/react" in packages and not themed:
        findings.append({"rule": "theme-not-set", "file": "package.json", "line": 1})
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("project", type=Path, help="folder holding package.json")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        findings = scan(args.project)
    except (OSError, ValueError, AttributeError) as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(findings, indent=2))
    else:
        for item in findings:
            print(f"{item['file']}:{item['line']}  {item['rule']}")
        print(f"{len(findings)} finding(s). Report only; each needs a human judgement.")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
