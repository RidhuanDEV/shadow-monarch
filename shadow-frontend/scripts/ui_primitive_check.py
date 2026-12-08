#!/usr/bin/env python3
"""Report raw native controls in product UI code, outside the primitive folder (read-only, stdlib only).

    python ui_primitive_check.py <dir> [--primitives components/ui]

Exit 0: clean. Exit 1: violations listed. Exit 2: nothing scanned (wrong path), so never read it as a pass.
Contract and limits: ../references/01-component-contract-and-exceptions.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SOURCE_SUFFIXES = {".tsx", ".jsx", ".vue", ".svelte"}
SKIP_DIRS = {"node_modules", "dist", "build", "coverage", ".next", ".nuxt", ".svelte-kit", "vendor", "__tests__", "__mocks__"}
SKIP_FILE = re.compile(r"\.(?:test|spec|stories|story)\.[jt]sx$", re.IGNORECASE)
DEFAULT_PRIMITIVES = ("components/ui",)
# Lowercase only: `<Button>` is a project component, `<button>` is the browser's.
TAG = re.compile(r"(?<![\"'`\w])<(button|input|select|textarea|dialog)(?=[\s/>])")
BROWSER_DIALOG = re.compile(r"(?<![\w.$])(?:(window|globalThis)\.)?(alert|confirm|prompt)\s*\(")
INPUT_TYPE = re.compile(r"(?<![\w:-])type\s*=\s*(?:\{\s*)?[\"'`]([\w-]+)[\"'`]")
ALLOWED_INPUT_TYPES = {"file", "hidden"}
PRAGMA = re.compile(r"ui-native-ok:\s*(?!\*/|-->|\})\S")
COMMENTS = re.compile(r"/\*.*?\*/|<!--.*?-->|(?<![:\\\w\"'`/])//[^\n]*", re.DOTALL)


def _blank(match: re.Match[str]) -> str:
    return "".join(char if char == "\n" else " " for char in match[0])


def _tag_text(source: str, start: int) -> str:
    """Return the opening tag, skipping `>` inside quotes or `{...}` expressions such as arrow functions."""
    depth, quote = 0, ""
    for index in range(start, len(source)):
        char = source[index]
        if quote:
            quote = "" if char == quote else quote
        elif char in "\"'`":
            quote = char
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
        elif char == ">" and depth <= 0:
            return source[start:index + 1]
    return source[start:]


def _declares(source: str, name: str) -> bool:
    """True when the file defines or imports its own `confirm`/`alert`/`prompt`, so a bare call is not the browser's."""
    return bool(re.search(
        rf"\b(?:const|let|var|function)\s+{name}\b|\bimport\b[^;\n]*\b{name}\b[^;\n]*\bfrom\b|"
        rf"\b(?:const|let|var)\s*[\[{{][^\]}}=]*\b{name}\b|^\s*(?:async\s+)?{name}\s*\([^)]*\)\s*\{{",
        source, re.MULTILINE,
    ))


def scan_source(source: str) -> list[tuple[int, str]]:
    """Return (line, finding) pairs for one file."""
    lines = source.splitlines()
    code = COMMENTS.sub(_blank, source)
    found: list[tuple[int, str]] = []

    def allowed(line: int) -> bool:
        return any(PRAGMA.search(lines[index]) for index in (line - 1, line - 2) if 0 <= index < len(lines))

    for match in TAG.finditer(code):
        tag = match[1]
        if tag == "input":
            kind = INPUT_TYPE.search(_tag_text(code, match.start()))
            if kind and kind[1].lower() in ALLOWED_INPUT_TYPES:
                continue
            label = f"<input type=\"{kind[1]}\">" if kind else "<input>"
        else:
            label = f"<{tag}>"
        line = code.count("\n", 0, match.start()) + 1
        if not allowed(line):
            found.append((line, label))
    for match in BROWSER_DIALOG.finditer(code):
        owner, name = match[1], match[2]
        if not owner and _declares(code, name):
            continue
        line = code.count("\n", 0, match.start()) + 1
        if not allowed(line):
            found.append((line, f"{name}()"))
    return sorted(found)


def source_files(root: Path, primitives: tuple[str, ...]) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.suffix.lower() not in SOURCE_SUFFIXES or SKIP_DIRS.intersection(relative.parts[:-1]):
            continue
        if SKIP_FILE.search(path.name) or not path.is_file():
            continue
        folder = f"/{path.resolve().parent.as_posix().lower()}/"
        if any(f"/{primitive.strip('/').lower()}/" in folder for primitive in primitives):
            continue
        files.append(path)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=Path)
    parser.add_argument("--primitives", action="append", help="primitive folder to skip (repeatable)")
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print(f"NOT_RUN: {args.root} is not a folder", file=sys.stderr)
        return 2
    files = source_files(args.root, tuple(args.primitives or DEFAULT_PRIMITIVES))
    if not files:
        print(f"NOT_RUN: no {', '.join(sorted(SOURCE_SUFFIXES))} feature files under {args.root}", file=sys.stderr)
        return 2
    total = 0
    for path in files:
        for line, label in scan_source(path.read_text(encoding="utf-8", errors="replace")):
            print(f"{path.relative_to(args.root).as_posix()}:{line}: raw {label} in feature code")
            total += 1
    print(f"{'FAIL' if total else 'PASS'}: {total} raw control(s) in {len(files)} file(s)")
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
