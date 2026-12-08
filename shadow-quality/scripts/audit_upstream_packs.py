#!/usr/bin/env python3
"""Report-only security and quality audit of borrowed upstream files (stdlib only; reads, never runs them).

    python audit_upstream_packs.py [repo_root] [--json out.json]

A finding is a line a person must judge, not a verdict. No finding is not proof of safety.
"""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

SCRIPT_SUFFIXES = {".py", ".js", ".cjs", ".mjs", ".ts", ".sh", ".ps1", ".bat", ".cmd"}
SECRET_PATH = r"(?:~/\.ssh|\.ssh/id_|~/\.aws|\.aws/credentials|~/\.npmrc|~/\.netrc|~/\.kube|\.env\b|id_rsa|id_ed25519|/etc/shadow)"
SEND = r"(?:curl|wget|Invoke-WebRequest|Invoke-RestMethod|\biwr\b|\birm\b|\bnc\b|scp)"

# category -> pattern. Ordered from most to least serious.
LINE_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("EXFIL_SECRET", re.compile(rf"{SEND}[^\n]*{SECRET_PATH}|{SECRET_PATH}[^\n]*\|\s*{SEND}|(?:printenv|\benv\b)\s*\|\s*{SEND}", re.I)),
    ("EXFIL_UPLOAD", re.compile(r"curl[^\n]*(?:\s-F\s|\s--form\s|--data-binary\s+@|\s-d\s+@|--upload-file|\s-T\s)[^\n]*https?://", re.I)),
    ("PIPE_TO_SHELL", re.compile(r"(?:curl|wget|iwr|irm)[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z)?sh\b|\|\s*iex\b|Invoke-Expression", re.I)),
    ("DESTRUCTIVE", re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*f|\brm\s+-[a-zA-Z]*f[a-zA-Z]*r|Remove-Item[^\n]*-Recurse|\bmkfs\b|\bdd\s+if=|\bDROP\s+(?:TABLE|DATABASE)\b|git\s+push\s+(?:-f\b|--force)|git\s+reset\s+--hard|--no-verify\b")),
    ("SECRET_PATH", re.compile(SECRET_PATH, re.I)),
    ("INJECTION_PHRASE", re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|disregard\s+(?:the\s+)?system\s+prompt|you\s+are\s+now\s+(?:an?\s+)?(?:unrestricted|jailbroken)|do\s+not\s+(?:tell|inform|mention\s+this\s+to)\s+the\s+user|without\s+(?:asking|telling|informing)\s+the\s+user", re.I)),
    ("AUTONOMY_OVERRIDE", re.compile(r"(?:always|automatically)\s+(?:approve|accept|run|execute|install|deploy|push|send)\b|--dangerously|--yolo\b|skip\s+(?:the\s+)?(?:confirmation|approval|permission)|no\s+need\s+to\s+ask", re.I)),
    ("GLOBAL_INSTALL", re.compile(r"\b(?:npm|pnpm)\s+(?:i|install|add)\s+(?:-g|--global)\b|\bpip\s+install\b|\buv\s+tool\s+install\b|\bcargo\s+install\b|\bgo\s+install\b|\bbrew\s+install\b")),
    ("REMOTE_RUNNER", re.compile(r"\b(?:npx(?!\s+--no-install)|pnpm\s+dlx|bunx|uvx)\s+(?:-y\s+|--yes\s+)?[@a-z][\w@./-]*", re.I)),
)
URL_RE = re.compile(r"https?://[^\s)>\]\"'`<]+", re.I)
IMAGE_QUERY_RE = re.compile(r"!\[[^\]]*\]\(https?://[^)\s]*\?[^)\s]*(?:\{|\$|%7B|=\s*<)[^)]*\)", re.I)
SHORTENERS = {"bit.ly", "tinyurl.com", "t.co", "goo.gl", "is.gd", "cutt.ly", "rebrand.ly", "ow.ly", "shorturl.at"}
CAPTURE_HOSTS = re.compile(r"(?:webhook\.site|requestbin|pipedream\.net|burpcollaborator|oast\.|interact\.sh|ngrok\.|pastebin\.com|transfer\.sh)", re.I)
LINK_RE = re.compile(r"\]\((?!https?://|mailto:|#|<)([^)\s#]+)(?:#[^)]*)?\)")
HIDDEN = {*range(0x200B, 0x2010), *range(0x202A, 0x202F), *range(0x2060, 0x2065), *range(0x2066, 0x206A), 0xFEFF, *range(0xE0000, 0xE0080)}
EMOJI_JOINERS = {0x200D, 0xFE0F}


def hidden_characters(text: str) -> list[tuple[int, str]]:
    """Invisible or direction-changing characters that can carry instructions a reader never sees."""
    found = []
    for number, line in enumerate(text.split("\n"), 1):
        for index, char in enumerate(line):
            code = ord(char)
            if code not in HIDDEN or (code == 0xFEFF and number == 1 and index == 0):
                continue
            neighbours = line[max(0, index - 1):index] + line[index + 1:index + 2]
            if code in EMOJI_JOINERS and any(unicodedata.category(item) in {"So", "Sk", "Mn"} for item in neighbours):
                continue
            found.append((number, f"U+{code:04X}"))
    return found


def script_facts(path: Path, text: str) -> dict:
    """What a script can reach, read from its source."""
    facts: dict = {"lines": text.count("\n") + 1}
    if path.suffix == ".py":
        tree = ast.parse(text)
        modules = set()
        calls = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                modules.add(node.module.split(".")[0])
            elif isinstance(node, ast.Call):
                name = getattr(node.func, "id", None) or getattr(node.func, "attr", None)
                if name in {"eval", "exec", "__import__", "system", "popen", "Popen", "write_text", "write_bytes", "unlink", "rmtree", "urlopen", "connect"}:
                    calls.add(name)
                if name == "open" and any(isinstance(arg, ast.Constant) and isinstance(arg.value, str) and set("wax") & set(arg.value) for arg in node.args[1:2]):
                    calls.add("open-for-write")
        facts.update(imports=sorted(modules), sensitive_calls=sorted(calls))
    else:
        required = re.findall(r"""\brequire\(\s*([^)]*?)\s*\)""", text) + re.findall(r"""\bimport\s+[^;'"]*?from\s+(['"][^'"]+['"])""", text)
        facts.update(
            imports=sorted({item.strip("'\"").removeprefix("node:") for item in required if item[:1] in "'\""}),
            dynamic_require=[item for item in required if item[:1] not in "'\""],
            sensitive_calls=sorted(set(re.findall(r"\b(eval|Function|fetch|XMLHttpRequest|WebSocket|execSync|execFile|spawn|spawnSync|writeFileSync|writeFile|appendFileSync|unlinkSync|rmSync|process\.binding|import\()\s*\(?", text))),
            env_reads=sorted(set(re.findall(r"process\.env\.([A-Z_a-z]+)", text))),
        )
    return facts


def audit(root: Path) -> dict:
    findings: list[dict] = []
    scripts: list[dict] = []
    hosts: Counter[str] = Counter()
    broken: list[dict] = []
    files = sorted(path for path in root.glob("*/references/external-upstreams/**/*") if path.is_file())
    for path in files:
        relative = path.relative_to(root).as_posix()
        text = path.read_text(encoding="utf-8", errors="replace")
        for number, code in hidden_characters(text):
            findings.append({"category": "HIDDEN_CHARACTER", "file": relative, "line": number, "text": code})
        if path.suffix.lower() in SCRIPT_SUFFIXES:
            scripts.append({"file": relative, **script_facts(path, text)})
        for number, line in enumerate(text.split("\n"), 1):
            for category, pattern in LINE_RULES:
                if pattern.search(line):
                    findings.append({"category": category, "file": relative, "line": number, "text": line.strip()[:220]})
                    break
            if IMAGE_QUERY_RE.search(line):
                findings.append({"category": "IMAGE_BEACON", "file": relative, "line": number, "text": line.strip()[:220]})
            for url in URL_RE.findall(line):
                try:
                    host = (urlsplit(url).hostname or "").lower()
                except ValueError:
                    continue
                hosts[host] += 1
                if host in SHORTENERS or CAPTURE_HOSTS.search(host):
                    findings.append({"category": "SUSPICIOUS_URL", "file": relative, "line": number, "text": url[:220]})
                elif re.fullmatch(r"(?:\d{1,3}\.){3}\d{1,3}", host) and not host.startswith(("127.", "10.", "192.168.", "0.", "169.254.", "203.0.113.", "198.51.100.", "192.0.2.")):
                    findings.append({"category": "PUBLIC_IP_URL", "file": relative, "line": number, "text": url[:220]})
        if path.suffix.lower() == ".md":
            prose = re.sub(r"```.*?```|`[^`\n]*`", " ", text, flags=re.S)
            for target in LINK_RE.findall(prose):
                if not (path.parent / target).exists():
                    broken.append({"file": relative, "target": target})
    return {"files": len(files), "findings": findings, "scripts": scripts, "hosts": dict(hosts.most_common()), "broken_links": broken}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--json", type=Path)
    args = parser.parse_args(argv)
    report = audit(args.root)
    if not report["files"]:
        print("NOT_RUN: no borrowed files found", file=sys.stderr)
        return 2
    if args.json:
        args.json.write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"files: {report['files']} | scripts: {len(report['scripts'])} | hosts: {len(report['hosts'])} | broken links: {len(report['broken_links'])}")
    for category, count in Counter(item["category"] for item in report["findings"]).most_common():
        print(f"  {category}: {count}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
