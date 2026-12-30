#!/usr/bin/env python3
"""Report raw native controls, unthemed primitive OS widgets, and hardcoded colors outside token files (read-only, stdlib only).

    python ui_primitive_check.py <dir> [--primitives components/ui] [--token-file tokens.css] [--no-color-check]

Exit 0: clean. Exit 1: violations listed. Exit 2: nothing scanned (wrong path), so never read it as a pass.
Contract and limits: ../references/01-component-contract-and-exceptions.md
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

SOURCE_SUFFIXES = {".tsx", ".jsx", ".vue", ".svelte"}
STYLE_SUFFIXES = {".css", ".scss", ".sass", ".less"}
SKIP_DIRS = {
    "node_modules",
    "dist",
    "build",
    "coverage",
    ".next",
    ".nuxt",
    ".svelte-kit",
    "vendor",
    "__tests__",
    "__mocks__",
}
SKIP_FILE = re.compile(r"\.(?:test|spec|stories|story)\.[jt]sx?$", re.IGNORECASE)
DEFAULT_PRIMITIVES = ("components/ui",)
DEFAULT_TOKEN_FILES = (
    "tokens.css",
    "tokens.scss",
    "tokens.ts",
    "tokens.js",
    "theme.css",
    "theme.scss",
    "theme.ts",
    "theme.js",
    "palette.css",
    "palette.ts",
    "variables.css",
    "variables.scss",
    "tailwind.config.ts",
    "tailwind.config.js",
    "tailwind.config.mjs",
    "tailwind.config.cjs",
)

# Lowercase only: `<Button>` is a project component, `<button>` is the browser's.
TAG = re.compile(r"(?<![\"'`\w])<(button|input|select|textarea|dialog)(?=[\s/>])")
BROWSER_DIALOG = re.compile(r"(?<![\w.$])(?:(window|globalThis)\.)?(alert|confirm|prompt)\s*\(")
INPUT_TYPE = re.compile(r"(?<![\w:-])type\s*=\s*(?:\{\s*)?[\"'`]([\w-]+)[\"'`]")
ALLOWED_INPUT_TYPES = {"file", "hidden"}
# Unthemed browser/OS popup widgets that must NOT leak even inside `components/ui/`.
PRIMITIVE_FORBIDDEN_INPUT_TYPES = {"date", "time", "datetime-local", "month", "week", "color"}
PRAGMA = re.compile(r"ui-native-ok:\s*(?!\*/|-->|\})\S")
TOKEN_PRAGMA = re.compile(r"ui-token-ok:\s*(?!\*/|-->|\})\S")
COMMENTS = re.compile(r"/\*.*?\*/|<!--.*?-->|(?<![:\\\w\"'`/])//[^\n]*", re.DOTALL)

# Hardcoded color literals outside token files (hex + literal rgb/hsl/oklch/oklab calls).
HEX_COLOR = re.compile(
    r"(?<![\w/&=?-])#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})(?![\w-])"
)
COLOR_FN = re.compile(
    r"(?<![\w-])(rgba?|hsla?|oklch|oklab)\s*\(\s*(?!var\s*\()",
    re.IGNORECASE,
)
HREF_OR_URL_FRAGMENT = re.compile(r"(?:href\s*=\s*(?:\{\s*)?[\"'`]|url\s*\(\s*[\"'`]?|id\s*=\s*(?:\{\s*)?[\"'`])\s*$")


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


def _has_pragma(lines: list[str], line: int, pragma: re.Pattern[str]) -> bool:
    return any(pragma.search(lines[index]) for index in (line - 1, line - 2) if 0 <= index < len(lines))


def scan_source(source: str) -> list[tuple[int, str]]:
    """Return (line, finding) pairs for one feature file."""
    lines = source.splitlines()
    code = COMMENTS.sub(_blank, source)
    found: list[tuple[int, str]] = []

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
        if not _has_pragma(lines, line, PRAGMA):
            found.append((line, label))
    for match in BROWSER_DIALOG.finditer(code):
        owner, name = match[1], match[2]
        if not owner and _declares(code, name):
            continue
        line = code.count("\n", 0, match.start()) + 1
        if not _has_pragma(lines, line, PRAGMA):
            found.append((line, f"{name}()"))
    return sorted(found)


def scan_primitive_source(source: str) -> list[tuple[int, str]]:
    """Return (line, finding) pairs for unthemed OS popup widgets inside `components/ui/`."""
    lines = source.splitlines()
    code = COMMENTS.sub(_blank, source)
    found: list[tuple[int, str]] = []

    for match in TAG.finditer(code):
        tag = match[1]
        label: str | None = None
        if tag == "select":
            label = "<select>"
        elif tag == "input":
            kind = INPUT_TYPE.search(_tag_text(code, match.start()))
            if kind and kind[1].lower() in PRIMITIVE_FORBIDDEN_INPUT_TYPES:
                label = f"<input type=\"{kind[1].lower()}\">"
        if label is None:
            continue
        line = code.count("\n", 0, match.start()) + 1
        if not _has_pragma(lines, line, PRAGMA):
            found.append((line, label))
    return sorted(found)


def _in_css_declaration_block(code: str, offset: int) -> bool:
    """True when offset lies inside `{ ... }` (a CSS declaration block rather than an ID selector)."""
    depth = 0
    for ch in code[:offset]:
        if ch == "{":
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
    return depth > 0


def scan_hardcoded_colors(source: str, *, is_stylesheet: bool = False) -> list[tuple[int, str]]:
    """Return (line, literal) pairs for hardcoded color literals outside token files."""
    lines = source.splitlines()
    code = COMMENTS.sub(_blank, source)
    found: list[tuple[int, str]] = []

    for match in HEX_COLOR.finditer(code):
        start = match.start()
        prefix = code[max(0, start - 32):start]
        if HREF_OR_URL_FRAGMENT.search(prefix):
            continue
        if is_stylesheet and not _in_css_declaration_block(code, start):
            continue
        line = code.count("\n", 0, start) + 1
        if not _has_pragma(lines, line, TOKEN_PRAGMA):
            found.append((line, match[0]))

    for match in COLOR_FN.finditer(code):
        line = code.count("\n", 0, match.start()) + 1
        if not _has_pragma(lines, line, TOKEN_PRAGMA):
            found.append((line, f"{match[1]}(...)"))

    return sorted(set(found))


def _is_primitive_path(path: Path, primitives: tuple[str, ...]) -> bool:
    folder = f"/{path.resolve().parent.as_posix().lower()}/"
    return any(f"/{primitive.strip('/').lower()}/" in folder for primitive in primitives)


def _is_token_file(path: Path, token_files: tuple[str, ...]) -> bool:
    name = path.name.lower()
    posix = path.as_posix().lower()
    for token in token_files:
        norm = token.strip("/").lower()
        if "/" in norm:
            if posix.endswith(f"/{norm}") or posix == norm:
                return True
        elif name == norm:
            return True
    return False


def source_files(root: Path, primitives: tuple[str, ...]) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.suffix.lower() not in SOURCE_SUFFIXES or SKIP_DIRS.intersection(relative.parts[:-1]):
            continue
        if SKIP_FILE.search(path.name) or not path.is_file():
            continue
        if _is_primitive_path(path, primitives):
            continue
        files.append(path)
    return files


def primitive_files(root: Path, primitives: tuple[str, ...]) -> list[Path]:
    files = []
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.suffix.lower() not in SOURCE_SUFFIXES or SKIP_DIRS.intersection(relative.parts[:-1]):
            continue
        if SKIP_FILE.search(path.name) or not path.is_file():
            continue
        if _is_primitive_path(path, primitives):
            files.append(path)
    return files


def color_target_files(root: Path, token_files: tuple[str, ...]) -> list[Path]:
    files = []
    suffixes = SOURCE_SUFFIXES | STYLE_SUFFIXES
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if path.suffix.lower() not in suffixes or SKIP_DIRS.intersection(relative.parts[:-1]):
            continue
        if SKIP_FILE.search(path.name) or not path.is_file():
            continue
        if _is_token_file(path, token_files):
            continue
        files.append(path)
    return files


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", type=Path)
    parser.add_argument("--primitives", action="append", help="primitive folder to scan with primitive-layer rules (repeatable)")
    parser.add_argument("--token-file", action="append", help="design token filename or relative path exempted from hardcoded-color checks (repeatable)")
    parser.add_argument("--no-color-check", action="store_true", help="skip hardcoded color literal check outside token files")
    parser.add_argument("--no-primitive-widget-check", action="store_true", help="skip unthemed OS popup widget check inside primitive folder")
    args = parser.parse_args(argv)
    if not args.root.is_dir():
        print(f"NOT_RUN: {args.root} is not a folder", file=sys.stderr)
        return 2
    primitives = tuple(args.primitives or DEFAULT_PRIMITIVES)
    token_files = tuple(args.token_file) + DEFAULT_TOKEN_FILES if args.token_file else DEFAULT_TOKEN_FILES

    files = source_files(args.root, primitives)
    if not files:
        print(f"NOT_RUN: no {', '.join(sorted(SOURCE_SUFFIXES))} feature files under {args.root}", file=sys.stderr)
        return 2

    total = 0
    for path in files:
        for line, label in scan_source(path.read_text(encoding="utf-8", errors="replace")):
            print(f"{path.relative_to(args.root).as_posix()}:{line}: raw {label} in feature code")
            total += 1

    prim_files = [] if args.no_primitive_widget_check else primitive_files(args.root, primitives)
    for path in prim_files:
        for line, label in scan_primitive_source(path.read_text(encoding="utf-8", errors="replace")):
            print(
                f"{path.relative_to(args.root).as_posix()}:{line}: raw unthemed OS widget {label} inside primitive layer "
                "(build a custom token-styled Select/DatePicker/ColorPicker or justify with ui-native-ok: <reason>)"
            )
            total += 1

    color_files = [] if args.no_color_check else color_target_files(args.root, token_files)
    for path in color_files:
        is_css = path.suffix.lower() in STYLE_SUFFIXES
        for line, literal in scan_hardcoded_colors(
            path.read_text(encoding="utf-8", errors="replace"),
            is_stylesheet=is_css,
        ):
            print(
                f"{path.relative_to(args.root).as_posix()}:{line}: hardcoded color {literal} outside token file "
                "(consume a semantic CSS/theme token or justify with ui-token-ok: <reason>)"
            )
            total += 1

    print(
        f"{'FAIL' if total else 'PASS'}: {total} violation(s) across "
        f"{len(files)} feature, {len(prim_files)} primitive, and {len(color_files)} style/component file(s)"
    )
    return 1 if total else 0


if __name__ == "__main__":
    raise SystemExit(main())
