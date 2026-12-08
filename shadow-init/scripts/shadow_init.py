#!/usr/bin/env python3
"""Add an optional Shadow Monarch context block to a project's AGENTS.md and CLAUDE.md (stdlib only).

    python shadow_init.py <project-dir> [--dry-run] [--update] [--only AGENTS.md]

Existing text is never changed: the block is appended, or the file is created. An existing block is left alone
unless --update, which replaces only the text between the markers after saving a copy beside the file.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

BEGIN = "<!-- BEGIN shadow-init (optional) -->"
END = "<!-- END shadow-init -->"
TARGETS = ("AGENTS.md", "CLAUDE.md")
SKIP_DIRS = {"node_modules", "vendor", ".git", "dist", "build", "target", ".venv", "venv", "__pycache__", ".next", "references"}

# dependency name -> (label, skills, language guide)
JS_PACKAGES = {
    "react": ("React", ("shadow-frontend", "shadow-accessibility"), "lang-TYPESCRIPT-NODE.md"),
    "next": ("Next.js", ("shadow-frontend", "modern-web-guidance"), "lang-TYPESCRIPT-NODE.md"),
    "vue": ("Vue", ("shadow-frontend", "shadow-accessibility"), "lang-TYPESCRIPT-NODE.md"),
    "svelte": ("Svelte", ("shadow-frontend", "shadow-accessibility"), "lang-TYPESCRIPT-NODE.md"),
    "@inertiajs/react": ("Inertia", ("shadow-frontend",), "lang-TYPESCRIPT-NODE.md"),
    "@inertiajs/vue3": ("Inertia", ("shadow-frontend",), "lang-TYPESCRIPT-NODE.md"),
    "tailwindcss": ("Tailwind CSS", ("antislop-ui",), None),
    "express": ("Express", ("shadow-api", "shadow-auth"), "lang-TYPESCRIPT-NODE.md"),
    "@nestjs/core": ("NestJS", ("shadow-api", "shadow-auth"), "lang-TYPESCRIPT-NODE.md"),
    "hono": ("Hono", ("shadow-api",), "lang-TYPESCRIPT-NODE.md"),
    "expo": ("Expo", ("shadow-mobile",), "lang-TYPESCRIPT-NODE.md"),
    "react-native": ("React Native", ("shadow-mobile",), "lang-TYPESCRIPT-NODE.md"),
    "prisma": ("Prisma", ("shadow-db", "shadow-data"), None),
    "drizzle-orm": ("Drizzle", ("shadow-db", "shadow-data"), None),
    "vitest": ("Vitest", ("shadow-test",), None),
    "jest": ("Jest", ("shadow-test",), None),
    "@playwright/test": ("Playwright", ("shadow-browser", "shadow-test"), None),
    "stripe": ("Stripe", ("shadow-integrate",), None),
}
PHP_PACKAGES = {"laravel/framework": ("Laravel", ("shadow-api", "shadow-auth", "shadow-db"), "lang-PHP-LARAVEL.md")}
PYTHON_PACKAGES = {
    "django": ("Django", ("shadow-api", "shadow-db"), "lang-PYTHON.md"),
    "fastapi": ("FastAPI", ("shadow-api", "shadow-db"), "lang-PYTHON.md"),
    "flask": ("Flask", ("shadow-api",), "lang-PYTHON.md"),
    "pytest": ("pytest", ("shadow-test",), "lang-PYTHON.md"),
}
# file name or suffix -> (label, skills, language guide)
MARKERS = {
    "go.mod": ("Go", ("shadow-api", "shadow-concurrency"), "lang-GO.md"),
    "Cargo.toml": ("Rust", ("shadow-api", "shadow-concurrency"), "lang-RUST.md"),
    "pom.xml": ("Java", ("shadow-api", "shadow-db"), "lang-JAVA-KOTLIN.md"),
    "build.gradle": ("JVM (Gradle)", ("shadow-api",), "lang-JAVA-KOTLIN.md"),
    "build.gradle.kts": ("Kotlin (Gradle)", ("shadow-api",), "lang-JAVA-KOTLIN.md"),
    "pubspec.yaml": ("Flutter", ("shadow-mobile",), "lang-DART-FLUTTER.md"),
    ".csproj": (".NET", ("shadow-api", "shadow-db"), "lang-DOTNET.md"),
    ".tf": ("Terraform", ("shadow-ops",), None),
    "Dockerfile": ("Docker", ("shadow-ops", "shadow-supplychain"), None),
    "docker-compose.yml": ("Docker Compose", ("shadow-ops",), None),
    "compose.yaml": ("Docker Compose", ("shadow-ops",), None),
}
ALWAYS = ("shadow-monarch", "shadow-quality", "shadow-git", "shadow-sec", "shadow-test")


def project_files(root: Path, depth: int = 3):
    for path in sorted(root.iterdir()):
        if path.is_symlink():
            continue
        if path.is_dir():
            if depth > 1 and path.name not in SKIP_DIRS:
                yield from project_files(path, depth - 1)
        else:
            yield path


def read_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def detect(root: Path) -> dict[str, tuple[tuple[str, ...], str | None]]:
    """Return label -> (skills, language guide) from manifests; evidence only, nothing guessed."""
    found: dict[str, tuple[tuple[str, ...], str | None]] = {}

    def add(entry: tuple[str, tuple[str, ...], str | None]) -> None:
        found[entry[0]] = (entry[1], entry[2])

    for path in project_files(root):
        if path.name == "package.json":
            data = read_json(path)
            names = {*data.get("dependencies", {}), *data.get("devDependencies", {})}
            for name in names & set(JS_PACKAGES):
                add(JS_PACKAGES[name])
            if "typescript" in names or (path.parent / "tsconfig.json").is_file():
                add(("TypeScript", ("shadow-quality",), "lang-TYPESCRIPT-NODE.md"))
        elif path.name == "composer.json":
            data = read_json(path)
            for name in {*data.get("require", {}), *data.get("require-dev", {})} & set(PHP_PACKAGES):
                add(PHP_PACKAGES[name])
            add(("PHP", ("shadow-quality",), "lang-PHP-LARAVEL.md"))
        elif path.name == "pyproject.toml" or re.fullmatch(r"requirements.*\.txt", path.name):
            text = path.read_text(encoding="utf-8", errors="ignore").lower()
            add(("Python", ("shadow-quality",), "lang-PYTHON.md"))
            for name, entry in PYTHON_PACKAGES.items():
                if re.search(rf"(?m)(?:^|[\"'\s]){name}\b(?!-)", text):
                    add(entry)
        elif path.name in MARKERS:
            add(MARKERS[path.name])
        elif path.suffix in MARKERS:
            add(MARKERS[path.suffix])
    if (root / ".github" / "workflows").is_dir() or (root / ".gitlab-ci.yml").is_file():
        add(("CI pipeline", ("shadow-ops", "shadow-release", "shadow-supplychain"), None))
    return found


def render(found: dict[str, tuple[tuple[str, ...], str | None]]) -> str:
    skills = sorted({skill for entry in found.values() for skill in entry[0]} - set(ALWAYS))
    guides = sorted({entry[1] for entry in found.values() if entry[1]})
    lines = [
        BEGIN,
        "## Shadow Monarch context (optional)",
        "",
        "**This section applies only if your coding agent has the `shadow-monarch` skill installed. If it does not, "
        "ignore everything down to the end marker.** Nothing here is required to contribute, and the project's own "
        "rules outside this section always take priority.",
        "",
        "With the skills installed:",
        "",
        "- Use `shadow-monarch` as the entry point and load every skill the task touches (no numeric limit).",
        f"- Detected in this repository: {', '.join(sorted(found)) if found else 'no known framework; inspect before choosing'}.",
    ]
    if skills:
        lines.append(f"- Load for this stack: {', '.join(f'`{name}`' for name in skills)}.")
    if guides:
        lines.append(f"- Language and framework guides (in `shadow-monarch/reference/`): {', '.join(f'`{name}`' for name in guides)}.")
    lines += [
        f"- Always applicable: {', '.join(f'`{name}`' for name in ALWAYS[1:])}.",
        "- Follow the versions, package manager and conventions this repository already uses; verify against its manifests and lockfiles.",
        END,
    ]
    return "\n".join(lines) + "\n"


def plan(path: Path, block: str, update: bool) -> tuple[str, bytes | None]:
    """Return (action, new bytes). Bytes outside our markers are preserved exactly."""
    if path.is_symlink():
        return "skip: it is a link; edit the real file yourself", None
    if not path.exists():
        return "create", f"# {path.stem}\n\n{block}".encode("utf-8")
    if not path.is_file():
        return "skip: not a regular file", None
    data = path.read_bytes()
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return "skip: not UTF-8 text", None
    newline = "\r\n" if "\r\n" in text else "\n"
    addition = block.replace("\n", newline)
    starts, ends = text.count(BEGIN), text.count(END)
    if starts or ends:
        if starts != 1 or ends != 1 or text.index(BEGIN) > text.index(END):
            return "skip: the shadow-init markers are damaged; fix them by hand", None
        if not update:
            return "keep: block already present (use --update to refresh only the block)", None
        bom = b"\xef\xbb\xbf" if data.startswith(b"\xef\xbb\xbf") else b""
        after = text[text.index(END) + len(END):]
        after = after[len(newline):] if after.startswith(newline) else after
        new = bom + (text[:text.index(BEGIN)] + addition + after).encode("utf-8")
        return ("update block", new) if new != data else ("keep: block is already current", None)
    if path.name == "CLAUDE.md" and re.search(r"(?m)^\s*@AGENTS\.md\s*$", text):
        return "skip: CLAUDE.md already imports AGENTS.md, which carries the block", None
    separator = "" if not text else (newline if text.endswith(newline) else newline * 2)
    return "append", data + (separator + addition).encode("utf-8")


def refuse_reason(root: Path) -> str:
    resolved = root.resolve()
    if not resolved.is_dir():
        return "the project folder does not exist"
    home = Path.home().resolve()
    # Other profiles sit beside this one only under a users folder; root's home is /root, so /app stays allowed.
    other_profile = resolved.parent == home.parent and home.parent.name.lower() in {"users", "home"}
    if resolved == Path(resolved.anchor) or resolved == home or other_profile:
        return "refusing a drive root or a user profile folder; pass the project folder"
    return ""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("project", type=Path)
    parser.add_argument("--dry-run", action="store_true", help="show the block and actions, write nothing")
    parser.add_argument("--update", action="store_true", help="refresh an existing block (a copy is saved first)")
    parser.add_argument("--only", choices=TARGETS, help="touch just this file")
    args = parser.parse_args(argv)
    reason = refuse_reason(args.project)
    if reason:
        print(f"REFUSED: {reason}", file=sys.stderr)
        return 2
    root = args.project.resolve()
    block = render(detect(root))
    if args.dry_run:
        print(block)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    for name in (args.only,) if args.only else TARGETS:
        path = root / name
        action, new = plan(path, block, args.update)
        if new is not None and not args.dry_run:
            if action == "update block":
                backup = path.with_name(f"{name}.shadow-init-{stamp}.bak")
                with open(backup, "xb") as handle:
                    handle.write(path.read_bytes())
                action += f" (previous copy: {backup.name})"
            path.write_bytes(new)
        print(f"{'would ' if args.dry_run and new is not None else ''}{action}: {name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
