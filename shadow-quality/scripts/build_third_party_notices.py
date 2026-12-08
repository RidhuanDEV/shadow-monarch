#!/usr/bin/env python3
"""Rewrite the borrowed-pack table in THIRD_PARTY_NOTICES.md from every UPSTREAM_PROVENANCE.json (stdlib only)."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HEADING = "## Borrowed skill packs"


def licence(summary: str) -> str:
    if summary.startswith("Apache"):
        return "Apache-2.0"
    if summary.startswith("Creative Commons"):
        return "CC0-1.0"
    if summary.startswith("License note"):
        return "MIT (declared upstream; no licence file)"
    return "MIT"


def table() -> str:
    rows: dict[tuple[str, str], dict] = {}
    for lock in sorted(ROOT.glob("*/UPSTREAM_PROVENANCE.json")):
        for pack in json.loads(lock.read_text(encoding="utf-8"))["vendored_packs"].values():
            url = str(pack.get("upstream_url", ""))
            if not url.startswith("http"):
                continue
            repository = re.sub(r"\.git$", "", url).removeprefix("https://github.com/")
            entry = rows.setdefault((repository, str(pack.get("git_commit", ""))[:10]), {"skills": set(), "licence": ""})
            entry["skills"].add(lock.parent.name)
            entry["licence"] = licence(str(pack.get("license_summary", "")))
    lines = [HEADING, "",
             "Copied as pinned reference material under `<skill>/references/external-upstreams/`, each with its licence file. "
             "Commits and file digests are locked in `<skill>/UPSTREAM_PROVENANCE.json`. Copyright stays with the authors.", "",
             "| Upstream repository | Commit | Licence | Used by |", "| --- | --- | --- | --- |"]
    for (repository, commit), entry in sorted(rows.items()):
        lines.append(f"| [{repository}](https://github.com/{repository}) | `{commit}` | {entry['licence']} | {', '.join(sorted(entry['skills']))} |")
    return "\n".join(lines) + "\n"


def main() -> int:
    path = ROOT / "THIRD_PARTY_NOTICES.md"
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    path.write_text(text.split("\n" + HEADING)[0].rstrip("\n") + "\n\n" + table(), encoding="utf-8", newline="\n")
    print("THIRD_PARTY_NOTICES.md updated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
